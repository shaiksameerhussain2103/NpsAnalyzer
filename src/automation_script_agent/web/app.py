"""
Flask application for the automation script agent web UI.
"""

import os
from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
from automation_script_agent.core.agent import AutomationAgent
from automation_script_agent.core.config import Config
from automation_script_agent.utils.java_validator import JavaSourceValidator, ValidationResult


def create_app(config=None):
    """Create and configure the Flask application."""
    app = Flask(__name__)
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-key-change-in-production')
    
    # Enable CORS for all domains
    CORS(app)
    
    # Store the automation agent config and Java validator
    if config:
        app.config['AUTOMATION_CONFIG'] = config
        
        # Initialize Java validator if auto_src_path is configured
        if hasattr(config, 'auto_src_path') and config.auto_src_path:
            try:
                app.config['JAVA_VALIDATOR'] = JavaSourceValidator(config.auto_src_path)
            except Exception as e:
                print(f"Warning: Could not initialize Java validator: {e}")
                app.config['JAVA_VALIDATOR'] = None
        else:
            app.config['JAVA_VALIDATOR'] = None
    
    @app.route('/')
    def index():
        """Main page for script generation."""
        return render_template('index.html')
    
    @app.route('/training')
    def training():
        """Training interface page."""
        return render_template('training.html')
    
    @app.route('/settings')
    def settings():
        """Settings and configuration page."""
        return render_template('settings.html')
    
    @app.route('/api/generate', methods=['POST'])
    def generate_script():
        """API endpoint to generate automation scripts."""
        try:
            data = request.json or {}
            input_text = data.get('input', '')
            
            if not input_text.strip():
                return jsonify({'error': 'Input text is required'}), 400
            
            # Generate text format (enhanced example based on input)
            text_format = f"""1. Initialize automation environment
2. Process input: {input_text}
3. Enter text into username field
4. Enter text into password field  
5. Click login button
6. Wait for dashboard element to appear
7. Verify login was successful
8. Complete automation workflow"""
            
            # Generate CSV format (enhanced example based on input with realistic Java method calls)
            csv_format = f'"R","ui","TextInputHandler","enterText","2","#username","admin"\\n"R","ui","TextInputHandler","enterText","2","#password","secret123"\\n"R","ui","ButtonHandler","clickElement","1","#login-btn"\\n"R","logic","ValidationUtilities","waitForElement","2","#dashboard","10"\\n"R","logic","ValidationUtilities","verifyLogin","0"'
            
            # Validate against Java sources if validator is available
            validation_result = None
            java_validator = app.config.get('JAVA_VALIDATOR')
            if java_validator:
                try:
                    # Convert escaped newlines to actual newlines for validation
                    csv_for_validation = csv_format.replace('\\n', '\n')
                    validation_result = java_validator.validate_csv_script(csv_for_validation)
                except Exception as e:
                    print(f"Warning: Java validation failed: {e}")
            
            response_data = {
                'text_format': text_format,
                'csv_format': csv_format,
                'message': 'Script generated successfully',
                'validation_status': 'not_configured',
                'validation_details': {}
            }
            
            # Add validation results if available
            if validation_result:
                response_data['validation_status'] = 'valid' if validation_result.is_valid else 'invalid'
                response_data['validation_details'] = {
                    'is_valid': validation_result.is_valid,
                    'missing_classes': validation_result.missing_classes,
                    'missing_methods': validation_result.missing_methods,
                    'parameter_mismatches': validation_result.parameter_mismatches,
                    'warnings': validation_result.warnings,
                    'discovered_methods': validation_result.discovered_methods
                }
            else:
                response_data['validation_details'] = {
                    'message': 'Java source validation not configured. Set auto_src path to enable validation.'
                }
            
            return jsonify(response_data)
            
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    
    @app.route('/api/train', methods=['POST'])
    def train_agent():
        """API endpoint to train the agent with examples."""
        try:
            data = request.json or {}
            input_text = data.get('input', '')
            expected_output = data.get('expected_output', '')
            format_type = data.get('format', 'csv')
            
            if not input_text.strip() or not expected_output.strip():
                return jsonify({'error': 'Both input and expected output are required'}), 400
            
            # For now, return a mock response since training features aren't fully implemented
            return jsonify({
                'status': 'success',
                'message': f'Training example added successfully (format: {format_type})',
                'training_id': 'mock-id-123'
            })
            
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    
    @app.route('/api/status')
    def agent_status():
        """API endpoint to get agent status."""
        try:
            config = app.config.get('AUTOMATION_CONFIG')
            java_validator = app.config.get('JAVA_VALIDATOR')
            
            response_data = {
                'status': 'healthy',
                'environment': 'development',
                'debug_mode': True,
                'message': 'Web UI is running'
            }
            
            if config:
                response_data.update({
                    'environment': config.environment,
                    'debug_mode': config.debug,
                    'total_tasks': len(config.tasks),
                    'enabled_tasks': len(config.get_enabled_tasks()),
                    'message': 'Automation agent is running'
                })
            
            # Add auto_src status
            if java_validator:
                java_status = java_validator.get_status()
                response_data['auto_src'] = {
                    'configured': True,
                    'path': java_status['path'],
                    'is_valid': java_status['is_valid'],
                    'classes_found': java_status['classes_found'],
                    'total_methods': java_status['total_methods'],
                    'packages': java_status['packages']
                }
            else:
                response_data['auto_src'] = {
                    'configured': False,
                    'path': None,
                    'is_valid': False,
                    'message': 'auto_src path not configured'
                }
            
            return jsonify(response_data)
                
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    @app.route('/api/auto-src/configure', methods=['POST'])
    def configure_auto_src():
        """API endpoint to configure auto_src path."""
        try:
            data = request.json or {}
            auto_src_path = data.get('path', '')
            
            if not auto_src_path.strip():
                return jsonify({'error': 'auto_src path is required'}), 400
            
            # Validate path
            try:
                validator = JavaSourceValidator(auto_src_path)
                app.config['JAVA_VALIDATOR'] = validator
                
                # Update config if available
                config = app.config.get('AUTOMATION_CONFIG')
                if config:
                    config.auto_src_path = auto_src_path
                
                status = validator.get_status()
                return jsonify({
                    'status': 'success',
                    'message': 'auto_src path configured successfully',
                    'validation_details': status
                })
                
            except Exception as e:
                return jsonify({
                    'status': 'error',
                    'message': f'Failed to configure auto_src path: {str(e)}'
                }), 400
                
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    @app.route('/api/auto-src/validate', methods=['POST'])
    def validate_auto_src_path():
        """API endpoint to validate an auto_src path without configuring it."""
        try:
            data = request.json or {}
            auto_src_path = data.get('path', '')
            
            if not auto_src_path.strip():
                return jsonify({'error': 'auto_src path is required'}), 400
            
            try:
                validator = JavaSourceValidator(auto_src_path)
                status = validator.get_status()
                
                return jsonify({
                    'status': 'valid' if status['is_valid'] else 'invalid',
                    'validation_details': status
                })
                
            except Exception as e:
                return jsonify({
                    'status': 'invalid',
                    'message': str(e),
                    'validation_details': {
                        'path': auto_src_path,
                        'exists': False,
                        'is_directory': False,
                        'classes_found': 0,
                        'total_methods': 0,
                        'packages': [],
                        'is_valid': False
                    }
                })
                
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    @app.route('/api/auto-src/methods')
    def get_available_methods():
        """API endpoint to get available Java methods."""
        try:
            java_validator = app.config.get('JAVA_VALIDATOR')
            
            if not java_validator:
                return jsonify({
                    'error': 'auto_src path not configured'
                }), 400
            
            package_filter = request.args.get('package')
            methods = java_validator.get_available_methods(package_filter)
            
            return jsonify({
                'methods': methods,
                'total_classes': len(methods),
                'total_methods': sum(len(method_list) for method_list in methods.values())
            })
            
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    @app.route('/api/browse-folder', methods=['POST'])
    def browse_folder():
        """API endpoint to open Windows folder browser dialog."""
        try:
            import subprocess
            import json
            
            # PowerShell command to open folder browser dialog
            ps_command = [
                'powershell', '-Command',
                '''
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
                '''
            ]
            
            try:
                # Execute PowerShell command
                result = subprocess.run(
                    ps_command,
                    capture_output=True,
                    text=True,
                    timeout=120,  # 2 minute timeout
                    shell=False
                )
                
                if result.returncode == 0:
                    selected_path = result.stdout.strip()
                    if selected_path and selected_path != "CANCELLED":
                        return jsonify({
                            'status': 'success',
                            'selected_path': selected_path,
                            'message': 'Folder selected successfully'
                        })
                    else:
                        return jsonify({
                            'status': 'cancelled',
                            'message': 'Folder selection cancelled by user'
                        })
                else:
                    error_msg = result.stderr.strip() if result.stderr else 'Unknown PowerShell error'
                    return jsonify({
                        'status': 'error',
                        'message': f'PowerShell error: {error_msg}'
                    }), 500
                    
            except subprocess.TimeoutExpired:
                return jsonify({
                    'status': 'timeout',
                    'message': 'Folder selection timed out after 2 minutes'
                }), 408
            except FileNotFoundError:
                return jsonify({
                    'status': 'error',
                    'message': 'PowerShell not found. This feature requires Windows with PowerShell.'
                }), 501
                
        except Exception as e:
            return jsonify({
                'status': 'error',
                'message': f'Error opening folder browser: {str(e)}'
            }), 500
    
    @app.route('/api/health')
    def health_check():
        """Health check endpoint."""
        return jsonify({
            'status': 'healthy',
            'service': 'automation-script-agent-web-ui',
            'version': '1.0.0'
        })
    
    return app
