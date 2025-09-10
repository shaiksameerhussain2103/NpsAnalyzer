"""
Vector database utilities for semantic search and training data storage.
"""

import json
import logging
import os
import signal
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    import chromadb
    from chromadb.config import Settings

    CHROMADB_AVAILABLE = True
except ImportError:
    chromadb = None
    Settings = None
    CHROMADB_AVAILABLE = False


class VectorDatabase:
    """
    Vector database wrapper for semantic search and training data storage.
    Uses ChromaDB for vector storage and similarity search.
    """

    def __init__(
        self,
        db_path: Optional[str] = None,
        collection_name: str = "automation_training",
    ):
        """
        Initialize vector database.

        Args:
            db_path: Path to database directory
            collection_name: Name of the collection for training data
        """
        self.db_path = db_path or str(Path.home() / ".automation_agent" / "vector_db")
        self.collection_name = collection_name
        self.logger = logging.getLogger(__name__)

        if not CHROMADB_AVAILABLE:
            self.logger.warning(
                "ChromaDB not available. Vector database functionality will be limited."
            )
            self.client = None
            self.collection = None
            return

        # Initialize ChromaDB client with signal handling protection
        try:
            os.makedirs(self.db_path, exist_ok=True)

            # Check if we're in a thread that can't handle signals
            import threading as thread_module

            is_main_thread = (
                thread_module.current_thread() is thread_module.main_thread()
            )

            if not is_main_thread:
                # We're in a non-main thread, use environment variable to disable signals
                os.environ["CHROMA_SERVER_NOFILE"] = "1"
                os.environ["CHROMA_WORKERS"] = "1"

            # Temporarily disable signal handling to prevent "signal only works in main thread" error
            original_handlers = {}
            signals_to_handle = [signal.SIGINT, signal.SIGTERM]

            for sig in signals_to_handle:
                try:
                    original_handlers[sig] = signal.signal(sig, signal.SIG_DFL)
                except (ValueError, OSError):
                    # Signal handling not available or already handled
                    pass

            try:
                if not CHROMADB_AVAILABLE or not chromadb or not Settings:
                    raise ImportError("ChromaDB not available")

                self.client = chromadb.PersistentClient(
                    path=self.db_path,
                    settings=Settings(
                        anonymized_telemetry=False, allow_reset=True, is_persistent=True
                    ),
                )
            finally:
                # Restore original signal handling
                for sig, handler in original_handlers.items():
                    try:
                        signal.signal(sig, handler)
                    except (ValueError, OSError):
                        pass  # Get or create collection
            try:
                self.collection = self.client.get_collection(collection_name)
                self.logger.info(f"Loaded existing collection: {collection_name}")
            except Exception:
                self.collection = self.client.create_collection(collection_name)
                self.logger.info(f"Created new collection: {collection_name}")

        except Exception as e:
            self.logger.error(f"Failed to initialize vector database: {e}")
            self.client = None
            self.collection = None

    @classmethod
    def initialize(
        cls, db_path: Optional[str] = None, force: bool = False
    ) -> Optional["VectorDatabase"]:
        """
        Initialize vector database with optional force recreation.

        Args:
            db_path: Path to database directory
            force: Force recreation of database

        Returns:
            VectorDatabase instance or None if initialization fails
        """
        if not CHROMADB_AVAILABLE:
            logging.getLogger(__name__).warning("ChromaDB not available")
            return None

        db_path = db_path or str(Path.home() / ".automation_agent" / "vector_db")

        if force and Path(db_path).exists():
            import shutil

            shutil.rmtree(db_path)
            logging.getLogger(__name__).info(f"Removed existing database: {db_path}")

        return cls(db_path)

    def add_training_example(
        self,
        training_id: str,
        input_text: str,
        expected_output: str,
        output_format: str = "csv",
    ) -> bool:
        """
        Add a training example to the vector database.

        Args:
            training_id: Unique identifier for the training example
            input_text: Natural language input
            expected_output: Expected automation script output
            output_format: Format of the output (csv, text, etc.)

        Returns:
            True if successful, False otherwise
        """
        if not self.collection:
            self.logger.warning("Vector database not available")
            return False

        try:
            # Create metadata
            metadata = {
                "output_format": output_format,
                "timestamp": time.time(),
                "input_length": len(input_text),
                "output_length": len(expected_output),
            }

            # Add to collection
            self.collection.add(
                documents=[input_text], metadatas=[metadata], ids=[training_id]
            )

            # Store full example in metadata (ChromaDB has size limits, so we might need separate storage)
            self._store_full_example(
                training_id, input_text, expected_output, output_format
            )

            self.logger.debug(f"Added training example: {training_id}")
            return True

        except Exception as e:
            self.logger.error(f"Error adding training example: {e}")
            return False

    def search_similar(self, input_text: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """
        Search for similar training examples.

        Args:
            input_text: Query text to find similar examples
            top_k: Number of top results to return

        Returns:
            List of similar examples with metadata
        """
        if not self.collection:
            self.logger.warning("Vector database not available")
            return []

        try:
            results = self.collection.query(
                query_texts=[input_text],
                n_results=top_k,
                include=["documents", "metadatas", "distances"],
            )

            similar_examples = []
            if results and results["documents"] and results["documents"][0]:
                for i, doc in enumerate(results["documents"][0]):
                    example_id = (
                        results["ids"][0][i] if results["ids"] else f"example_{i}"
                    )
                    metadata = (
                        results["metadatas"][0][i] if results["metadatas"] else {}
                    )
                    distance = (
                        results["distances"][0][i] if results["distances"] else 1.0
                    )

                    # Load full example data
                    full_example = self._load_full_example(example_id)

                    similar_examples.append(
                        {
                            "id": example_id,
                            "input": doc,
                            "output": full_example.get("output", ""),
                            "format": metadata.get("output_format", "csv"),
                            "similarity": 1.0
                            - distance,  # Convert distance to similarity
                            "metadata": metadata,
                        }
                    )

            return similar_examples

        except Exception as e:
            self.logger.error(f"Error searching similar examples: {e}")
            return []

    def get_collection_size(self) -> int:
        """
        Get the number of examples in the collection.

        Returns:
            Number of training examples
        """
        if not self.collection:
            return 0

        try:
            return self.collection.count()
        except Exception as e:
            self.logger.error(f"Error getting collection size: {e}")
            return 0

    def get_collection_count(self) -> int:
        """
        Get the number of collections in the database.

        Returns:
            Number of collections
        """
        if not self.client:
            return 0

        try:
            collections = self.client.list_collections()
            return len(collections)
        except Exception as e:
            self.logger.error(f"Error getting collection count: {e}")
            return 0

    def get_db_path(self) -> str:
        """
        Get the database path.

        Returns:
            Database directory path
        """
        return self.db_path

    def _store_full_example(
        self,
        training_id: str,
        input_text: str,
        expected_output: str,
        output_format: str,
    ) -> None:
        """
        Store full training example data separately (for large outputs).

        Args:
            training_id: Training example ID
            input_text: Input text
            expected_output: Expected output
            output_format: Output format
        """
        try:
            examples_dir = Path(self.db_path) / "examples"
            examples_dir.mkdir(exist_ok=True)

            example_file = examples_dir / f"{training_id}.json"
            example_data = {
                "id": training_id,
                "input": input_text,
                "output": expected_output,
                "format": output_format,
                "timestamp": time.time(),
            }

            with open(example_file, "w", encoding="utf-8") as f:
                json.dump(example_data, f, indent=2, ensure_ascii=False)

        except Exception as e:
            self.logger.error(f"Error storing full example {training_id}: {e}")

    def _load_full_example(self, training_id: str) -> Dict[str, Any]:
        """
        Load full training example data.

        Args:
            training_id: Training example ID

        Returns:
            Full example data or empty dict if not found
        """
        try:
            examples_dir = Path(self.db_path) / "examples"
            example_file = examples_dir / f"{training_id}.json"

            if example_file.exists():
                with open(example_file, "r", encoding="utf-8") as f:
                    return json.load(f)

        except Exception as e:
            self.logger.error(f"Error loading full example {training_id}: {e}")

        return {}

    def delete_example(self, training_id: str) -> bool:
        """
        Delete a training example.

        Args:
            training_id: Training example ID

        Returns:
            True if successful, False otherwise
        """
        if not self.collection:
            return False

        try:
            # Delete from collection
            self.collection.delete(ids=[training_id])

            # Delete full example file
            examples_dir = Path(self.db_path) / "examples"
            example_file = examples_dir / f"{training_id}.json"
            if example_file.exists():
                example_file.unlink()

            return True

        except Exception as e:
            self.logger.error(f"Error deleting example {training_id}: {e}")
            return False

    def reset_database(self) -> bool:
        """
        Reset the entire database.

        Returns:
            True if successful, False otherwise
        """
        if not self.client:
            return False

        try:
            # Delete collection
            self.client.delete_collection(self.collection_name)

            # Recreate collection
            self.collection = self.client.create_collection(self.collection_name)

            # Remove example files
            examples_dir = Path(self.db_path) / "examples"
            if examples_dir.exists():
                import shutil

                shutil.rmtree(examples_dir)

            self.logger.info("Vector database reset successfully")
            return True

        except Exception as e:
            self.logger.error(f"Error resetting database: {e}")
            return False

    def export_training_data(self, output_file: str) -> bool:
        """
        Export all training data to a JSON file.

        Args:
            output_file: Path to output JSON file

        Returns:
            True if successful, False otherwise
        """
        try:
            if not self.collection:
                return False

            # Get all documents
            results = self.collection.get(include=["documents", "metadatas"])

            if not results or not results["documents"]:
                return True  # Empty database is OK

            # Load full examples
            training_data = []
            for i, doc in enumerate(results["documents"]):
                example_id = results["ids"][i] if results["ids"] else f"example_{i}"
                full_example = self._load_full_example(example_id)

                if full_example:
                    training_data.append(full_example)

            # Write to file
            with open(output_file, "w", encoding="utf-8") as f:
                json.dump(training_data, f, indent=2, ensure_ascii=False)

            self.logger.info(
                f"Exported {len(training_data)} training examples to {output_file}"
            )
            return True

        except Exception as e:
            self.logger.error(f"Error exporting training data: {e}")
            return False
