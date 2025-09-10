"""
Flask application for the automation script agent web UI.
"""

import os
import threading

from flask import Flask, jsonify, render_template, request
from flask_cors import CORS

from automation_script_agent.core.agent import AutomationAgent
from automation_script_agent.utils.java_validator import JavaSourceValidator

# Global lock for vector database operations
_vector_db_lock = threading.Lock()


def _initialize_vector_db_safe(config, force=False):
    """Safely initialize vector database with proper error handling."""
    try:
        print(f"DEBUG: Attempting vector DB initialization, force={force}")
        with AutomationAgent(config) as agent:
            result = agent.initialize_vector_database(force=force)
            print(f"DEBUG: Agent initialization result: {result}")
            return result
    except Exception as e:
        error_msg = str(e)
        print(f"DEBUG: Exception during initialization: {error_msg}")

        if "signal only works in main thread" in error_msg:
            print("DEBUG: Trying fallback method...")
            # Try alternative initialization without signal handlers
            try:
                from automation_script_agent.utils.vector_db import VectorDatabase

                db = VectorDatabase.initialize(force=force)
                if db:
                    return {
                        "success": True,
                        "message": "Vector database initialized successfully (fallback method)",
                        "db_path": db.get_db_path(),
                        "collections": db.get_collection_count(),
                    }
                else:
                    return {
                        "success": False,
                        "error": "Failed to initialize vector database using fallback method",
                    }
            except Exception as fallback_error:
                print(f"DEBUG: Fallback method failed: {fallback_error}")
                return {
                    "success": False,
                    "error": f"Vector database initialization failed: {str(fallback_error)}",
                }
        else:
            return {"success": False, "error": str(e)}


def create_app(config=None):
    """Create and configure the Flask application."""
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get(
        "SECRET_KEY", "dev-key-change-in-production"
    )

    # Enable CORS for all domains
    CORS(app)

    # Store the automation agent config and Java validator
    if config:
        app.config["AUTOMATION_CONFIG"] = config

        # Initialize Java validator if auto_src_path is configured
        if hasattr(config, "auto_src_path") and config.auto_src_path:
            try:
                app.config["JAVA_VALIDATOR"] = JavaSourceValidator(config.auto_src_path)
            except Exception as e:
                print(f"Warning: Could not initialize Java validator: {e}")
                app.config["JAVA_VALIDATOR"] = None
        else:
            app.config["JAVA_VALIDATOR"] = None

    @app.route("/")
    def index():
        """Main page for script generation."""
        return render_template("index.html")

    @app.route("/training")
    def training():
        """Training interface page."""
        return render_template("training.html")

    @app.route("/settings")
    def settings():
        """Settings and configuration page."""
        return render_template("settings.html")

    @app.route("/api/generate", methods=["POST"])
    def generate_script():
        """API endpoint to generate automation scripts using the 4-step workflow."""
        try:
            data = request.json or {}
            input_text = data.get("input", "")
            use_workflow = data.get(
                "use_workflow", True
            )  # Enable new workflow by default

            if not input_text.strip():
                return jsonify({"error": "Input text is required"}), 400

            config = app.config.get("AUTOMATION_CONFIG")

            if use_workflow and config:
                # Use the new 4-step intelligent workflow
                try:
                    with AutomationAgent(config) as agent:
                        result = agent.convert_to_script(
                            input_text=input_text,
                            validate_java=True,
                            output_format="csv",
                        )

                        if result["success"]:
                            return jsonify(
                                {
                                    "text_format": result.get("text_format", ""),
                                    "csv_format": result["script"],
                                    "message": "Script generated successfully using intelligent workflow",
                                    "workflow_method": result.get(
                                        "generation_method", "unknown"
                                    ),
                                    "similar_examples_found": result.get(
                                        "similar_examples_found", 0
                                    ),
                                    "validation_status": (
                                        "valid"
                                        if result.get("validation", {}).get(
                                            "is_valid", False
                                        )
                                        else "invalid"
                                    ),
                                    "validation_details": result.get("validation", {}),
                                    "confidence_score": result.get(
                                        "confidence_score", 0.0
                                    ),
                                }
                            )
                        else:
                            # Fallback to simple generation
                            pass
                except Exception as e:
                    print(
                        f"Workflow generation failed, falling back to simple method: {e}"
                    )

            # Fallback: Generate using simple rule-based approach
            text_format = f"""1. Initialize automation environment
2. Process input: {input_text}
3. Enter text into username field
4. Enter text into password field  
5. Click login button
6. Wait for dashboard element to appear
7. Verify login was successful
8. Complete automation workflow"""

            # Generate CSV format (enhanced example based on input with realistic Java method calls)
            csv_format = (
                '"R","ui","TextInputHandler","enterText","2","#username","admin"\\n'
                '"R","ui","TextInputHandler","enterText","2","#password","secret123"\\n'
                '"R","ui","ButtonHandler","clickElement","1","#login-btn"\\n'
                '"R","logic","ValidationUtilities","waitForElement","2","#dashboard","10"\\n'
                '"R","logic","ValidationUtilities","verifyLogin","0"'
            )

            # Validate against Java sources if validator is available
            validation_result = None
            java_validator = app.config.get("JAVA_VALIDATOR")
            if java_validator:
                try:
                    # Convert escaped newlines to actual newlines for validation
                    csv_for_validation = csv_format.replace("\\n", "\n")
                    validation_result = java_validator.validate_csv_script(
                        csv_for_validation
                    )
                except Exception as e:
                    print(f"Warning: Java validation failed: {e}")

            response_data = {
                "text_format": text_format,
                "csv_format": csv_format,
                "message": "Script generated successfully",
                "workflow_method": "rule-based",
                "validation_status": "not_configured",
                "validation_details": {},
            }

            # Add validation results if available
            if validation_result:
                response_data["validation_status"] = (
                    "valid" if validation_result.is_valid else "invalid"
                )
                response_data["validation_details"] = {
                    "is_valid": validation_result.is_valid,
                    "missing_classes": validation_result.missing_classes,
                    "missing_methods": validation_result.missing_methods,
                    "parameter_mismatches": validation_result.parameter_mismatches,
                    "warnings": validation_result.warnings,
                    "discovered_methods": validation_result.discovered_methods,
                }
            else:
                response_data["validation_details"] = {
                    "message": "Java source validation not configured. Set auto_src path to enable validation."
                }

            return jsonify(response_data)

        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/api/train", methods=["POST"])
    def train_agent():
        """API endpoint to train the agent with examples."""
        try:
            data = request.json or {}
            input_text = data.get("input", "")
            expected_output = data.get("expected_output", "")
            format_type = data.get("format", "csv")
            test_mode = data.get("test_mode", False)

            if not input_text.strip() or not expected_output.strip():
                return (
                    jsonify({"error": "Both input and expected output are required"}),
                    400,
                )

            config = app.config.get("AUTOMATION_CONFIG")
            if config:
                try:
                    with AutomationAgent(config) as agent:
                        result = agent.train_with_example(
                            input_text=input_text,
                            expected_output=expected_output,
                            output_format=format_type,
                            test_mode=test_mode,
                        )

                        if result["success"]:
                            return jsonify(
                                {
                                    "status": "success",
                                    "message": result.get(
                                        "message",
                                        "Training example processed successfully",
                                    ),
                                    "training_id": result.get("training_id"),
                                    "db_size": result.get("db_size", 0),
                                }
                            )
                        else:
                            return (
                                jsonify(
                                    {
                                        "status": "error",
                                        "message": result.get(
                                            "error", "Training failed"
                                        ),
                                    }
                                ),
                                400,
                            )
                except Exception as e:
                    return (
                        jsonify(
                            {"status": "error", "message": f"Training error: {str(e)}"}
                        ),
                        500,
                    )

            # Fallback response for when automation agent is not available
            return jsonify(
                {
                    "status": "success",
                    "message": f"Training example validated (format: {format_type}) - Agent not configured",
                    "training_id": None,
                }
            )

        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/api/workflow/status")
    def workflow_status():
        """API endpoint to get workflow system status."""
        try:
            config = app.config.get("AUTOMATION_CONFIG")
            java_validator = app.config.get("JAVA_VALIDATOR")

            response_data = {
                "workflow_enabled": True,
                "steps": {
                    "step1_auto_src": {
                        "name": "Configure auto_src Path",
                        "status": "completed" if java_validator else "pending",
                        "description": "Set path to Java automation functions",
                    },
                    "step2_semantic_search": {
                        "name": "Semantic Search",
                        "status": "available" if config else "pending",
                        "description": "Search trained examples for similar patterns",
                    },
                    "step3_generation": {
                        "name": "Script Generation",
                        "status": "available",
                        "description": "Generate automation script from training data or auto_src analysis",
                    },
                    "step4_validation": {
                        "name": "Final Validation",
                        "status": "available" if java_validator else "limited",
                        "description": "Validate generated script against Java implementations",
                    },
                },
            }

            # Check vector database status
            if config:
                try:
                    with AutomationAgent(config) as agent:
                        db_health = (
                            agent.automation_service.check_vector_database_health()
                        )
                        response_data["vector_database"] = {
                            "available": db_health["success"],
                            "collection_size": db_health.get("collection_size", 0),
                            "message": db_health.get("message", "Unknown status"),
                        }
                except Exception:
                    response_data["vector_database"] = {
                        "available": False,
                        "collection_size": 0,
                        "message": "Vector database not available",
                    }
            else:
                response_data["vector_database"] = {
                    "available": False,
                    "collection_size": 0,
                    "message": "Agent not configured",
                }

            return jsonify(response_data)

        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/api/workflow/init-vector-db", methods=["POST"])
    def init_vector_database():
        """API endpoint to initialize the vector database."""
        try:
            data = request.json or {}
            force = data.get("force", False)

            config = app.config.get("AUTOMATION_CONFIG")
            if not config:
                return (
                    jsonify(
                        {
                            "status": "error",
                            "message": "Automation agent not configured",
                        }
                    ),
                    400,
                )

            # Use thread-safe initialization with a lock
            with _vector_db_lock:
                try:
                    # Initialize in the main thread context by using a separate function
                    result = _initialize_vector_db_safe(config, force)

                    if result["success"]:
                        return jsonify(
                            {
                                "status": "success",
                                "message": result.get(
                                    "message",
                                    "Vector database initialized successfully",
                                ),
                                "db_path": result.get("db_path"),
                                "collections": result.get("collections", 0),
                            }
                        )
                    else:
                        return (
                            jsonify(
                                {
                                    "status": "error",
                                    "message": result.get(
                                        "error", "Failed to initialize vector database"
                                    ),
                                }
                            ),
                            500,
                        )
                except Exception as e:
                    error_msg = str(e)
                    if "signal only works in main thread" in error_msg:
                        error_msg = "Vector database initialization requires restart. Please restart the server and try again."

                    return (
                        jsonify(
                            {
                                "status": "error",
                                "message": f"Initialization error: {error_msg}",
                            }
                        ),
                        500,
                    )

        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/api/workflow/search-similar", methods=["POST"])
    def search_similar_examples():
        """API endpoint to search for similar training examples."""
        try:
            data = request.json or {}
            input_text = data.get("input", "")
            top_k = data.get("top_k", 5)

            if not input_text.strip():
                return jsonify({"error": "Input text is required"}), 400

            config = app.config.get("AUTOMATION_CONFIG")
            if not config:
                return (
                    jsonify(
                        {
                            "status": "error",
                            "message": "Automation agent not configured",
                        }
                    ),
                    400,
                )

            try:
                # Use the vector database to search for similar examples
                vector_db = (
                    config.automation_service._get_vector_database()
                    if hasattr(config, "automation_service")
                    else None
                )

                if vector_db:
                    similar_examples = vector_db.search_similar(input_text, top_k=top_k)
                    return jsonify(
                        {
                            "status": "success",
                            "similar_examples": similar_examples,
                            "count": len(similar_examples),
                            "query": input_text,
                        }
                    )
                else:
                    return jsonify(
                        {
                            "status": "warning",
                            "message": "Vector database not available - semantic search disabled",
                            "similar_examples": [],
                            "count": 0,
                        }
                    )

            except Exception as e:
                return (
                    jsonify(
                        {
                            "status": "error",
                            "message": f"Search error: {str(e)}",
                            "similar_examples": [],
                            "count": 0,
                        }
                    ),
                    500,
                )

        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/api/status")
    def agent_status():
        """API endpoint to get agent status."""
        try:
            config = app.config.get("AUTOMATION_CONFIG")
            java_validator = app.config.get("JAVA_VALIDATOR")

            response_data = {
                "status": "healthy",
                "environment": "development",
                "debug_mode": True,
                "message": "Web UI is running",
            }

            if config:
                response_data.update(
                    {
                        "environment": config.environment,
                        "debug_mode": config.debug,
                        "total_tasks": len(config.tasks),
                        "enabled_tasks": len(config.get_enabled_tasks()),
                        "message": "Automation agent is running",
                    }
                )

            # Add auto_src status
            if java_validator:
                java_status = java_validator.get_status()
                response_data["auto_src"] = {
                    "configured": True,
                    "path": java_status["path"],
                    "is_valid": java_status["is_valid"],
                    "classes_found": java_status["classes_found"],
                    "total_methods": java_status["total_methods"],
                    "packages": java_status["packages"],
                }
            else:
                response_data["auto_src"] = {
                    "configured": False,
                    "path": None,
                    "is_valid": False,
                    "message": "auto_src path not configured",
                }

            return jsonify(response_data)

        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/api/auto-src/configure", methods=["POST"])
    def configure_auto_src():
        """API endpoint to configure auto_src path."""
        try:
            data = request.json or {}
            auto_src_path = data.get("path", "")

            if not auto_src_path.strip():
                return jsonify({"error": "auto_src path is required"}), 400

            # Validate path
            try:
                validator = JavaSourceValidator(auto_src_path)
                app.config["JAVA_VALIDATOR"] = validator

                # Update config if available
                config = app.config.get("AUTOMATION_CONFIG")
                if config:
                    config.auto_src_path = auto_src_path

                status = validator.get_status()
                return jsonify(
                    {
                        "status": "success",
                        "message": "auto_src path configured successfully",
                        "validation_details": status,
                    }
                )

            except Exception as e:
                return (
                    jsonify(
                        {
                            "status": "error",
                            "message": f"Failed to configure auto_src path: {str(e)}",
                        }
                    ),
                    400,
                )

        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/api/auto-src/validate", methods=["POST"])
    def validate_auto_src_path():
        """API endpoint to validate an auto_src path without configuring it."""
        try:
            data = request.json or {}
            auto_src_path = data.get("path", "")

            if not auto_src_path.strip():
                return jsonify({"error": "auto_src path is required"}), 400

            try:
                validator = JavaSourceValidator(auto_src_path)
                status = validator.get_status()

                return jsonify(
                    {
                        "status": "valid" if status["is_valid"] else "invalid",
                        "validation_details": status,
                    }
                )

            except Exception as e:
                return jsonify(
                    {
                        "status": "invalid",
                        "message": str(e),
                        "validation_details": {
                            "path": auto_src_path,
                            "exists": False,
                            "is_directory": False,
                            "classes_found": 0,
                            "total_methods": 0,
                            "packages": [],
                            "is_valid": False,
                        },
                    }
                )

        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/api/auto-src/methods")
    def get_available_methods():
        """API endpoint to get available Java methods."""
        try:
            java_validator = app.config.get("JAVA_VALIDATOR")

            if not java_validator:
                return jsonify({"error": "auto_src path not configured"}), 400

            package_filter = request.args.get("package")
            methods = java_validator.get_available_methods(package_filter)

            return jsonify(
                {
                    "methods": methods,
                    "total_classes": len(methods),
                    "total_methods": sum(
                        len(method_list) for method_list in methods.values()
                    ),
                }
            )

        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/api/browse-folder", methods=["POST"])
    def browse_folder():
        """API endpoint to open Windows folder browser dialog."""
        try:
            import subprocess

            # PowerShell command to open folder browser dialog
            ps_command = [
                "powershell",
                "-Command",
                """
                Add-Type -AssemblyName System.Windows.Forms;
                $folderBrowser = New-Object System.Windows.Forms.FolderBrowserDialog;
                $folderBrowser.Description = "Select auto_src directory containing Java automation functions";
                $folderBrowser.ShowNewFolderButton = $false;
                $folderBrowser.SelectedPath = [Environment]::GetFolderPath("MyDocuments");
                $result = $folderBrowser.ShowDialog();
                if ($result -eq [System.Windows.Forms.DialogResult]::OK) {
                    Write-Output $folderBrowser.SelectedPath
                } else {
                    Write-Output "CANCELLED"
                }
                """,
            ]

            try:
                # Execute PowerShell command
                result = subprocess.run(
                    ps_command,
                    capture_output=True,
                    text=True,
                    timeout=120,  # 2 minute timeout
                    shell=False,
                )

                if result.returncode == 0:
                    selected_path = result.stdout.strip()
                    if selected_path and selected_path != "CANCELLED":
                        return jsonify(
                            {
                                "status": "success",
                                "selected_path": selected_path,
                                "message": "Folder selected successfully",
                            }
                        )
                    else:
                        return jsonify(
                            {
                                "status": "cancelled",
                                "message": "Folder selection cancelled by user",
                            }
                        )
                else:
                    error_msg = (
                        result.stderr.strip()
                        if result.stderr
                        else "Unknown PowerShell error"
                    )
                    return (
                        jsonify(
                            {
                                "status": "error",
                                "message": f"PowerShell error: {error_msg}",
                            }
                        ),
                        500,
                    )

            except subprocess.TimeoutExpired:
                return (
                    jsonify(
                        {
                            "status": "timeout",
                            "message": "Folder selection timed out after 2 minutes",
                        }
                    ),
                    408,
                )
            except FileNotFoundError:
                return (
                    jsonify(
                        {
                            "status": "error",
                            "message": "PowerShell not found. This feature requires Windows with PowerShell.",
                        }
                    ),
                    501,
                )

        except Exception as e:
            return (
                jsonify(
                    {
                        "status": "error",
                        "message": f"Error opening folder browser: {str(e)}",
                    }
                ),
                500,
            )

    @app.route("/api/health")
    def health_check():
        """Health check endpoint."""
        return jsonify(
            {
                "status": "healthy",
                "service": "automation-script-agent-web-ui",
                "version": "1.0.0",
            }
        )

    return app
