"""
Voice Command Handler for Performance Snapshot Analyzer
Handles speech recognition and command processing for the Streamlit app.
"""

import io
import os
import re
import threading
import time
from typing import Dict, Any, Optional, Tuple, Callable

try:
    import speech_recognition as sr
except ImportError:
    sr = None

import streamlit as st
from pathlib import Path


class VoiceCommandHandler:
    """Handles voice command recognition and execution."""
    
    def __init__(self):
        """Initialize the voice command handler."""
        if not sr:
            st.warning("Speech recognition library not available. Voice commands will be disabled.")
            self.microphone = None
            self.recognizer = None
            return
            
        self.recognizer = sr.Recognizer()
        self.microphone = None
        self.is_listening = False
        self.continuous_listening = False
        self.last_command = ""
        self.command_history = []
        
        # Initialize microphone with error handling
        try:
            self.microphone = sr.Microphone()
            # Adjust for ambient noise
            with self.microphone as source:
                self.recognizer.adjust_for_ambient_noise(source, duration=1)
        except Exception as e:
            st.warning(f"Microphone initialization failed: {e}. Voice commands will be disabled.")
            self.microphone = None
    
    def _normalize_command(self, text: str) -> str:
        """Normalize voice command text for better matching."""
        if not text:
            return ""
        
        # Convert to lowercase and remove extra whitespace
        text = text.lower().strip()
        
        # Remove common filler words and phrases
        filler_words = ['go to', 'open', 'show me', 'navigate to', 'take me to', 'switch to']
        for filler in filler_words:
            text = text.replace(filler, ' ')
        
        # Normalize punctuation and special characters
        text = re.sub(r'[^\w\s]', ' ', text)  # Remove punctuation
        text = re.sub(r'\s+', ' ', text)      # Normalize whitespace
        text = text.strip()
        
        # Common speech-to-text corrections and variations
        replacements = {
            # Curator variations
            'snap shot curator': 'snapshot curator',
            'snapshot creator': 'snapshot curator', 
            'snapshot cureator': 'snapshot curator',
            'snap shot creator': 'snapshot curator',
            'snap shot cureator': 'snapshot curator',
            'curator': 'curator',
            
            # Comparison variations
            'ai analysis': 'comparison',
            'a i analysis': 'comparison',
            'comparison analysis': 'comparison',
            
            # LLM variations
            'l l m': 'llm',
            'llm powered': 'llm',
            'language model': 'llm',
            
            # Hotspot variations
            'hot spot': 'hotspot',
            'tree view': 'hotspot',
            'tree viewer': 'hotspot',
            
            # File operations
            'upload file': 'upload',
            'load file': 'upload',
            'select file': 'upload',
            'choose file': 'upload',
            'split file': 'split',
            'split csv': 'split',
            'divide file': 'split',
            'process file': 'split'
        }
        
        # Apply replacements
        for old, new in replacements.items():
            text = text.replace(old, new)
        
        return text
    
    def _is_relevant_command(self, text: str) -> bool:
        """Check if the spoken text is a relevant voice command."""
        if not text:
            return False
        
        normalized = self._normalize_command(text)
        
        # Define relevant command keywords
        relevant_keywords = [
            # Navigation
            'curator', 'snapshot', 'comparison', 'analysis', 'llm', 'hotspot', 'tree', 'viewer',
            # File operations  
            'upload', 'load', 'select', 'choose', 'split', 'divide', 'process', 'file', 'csv',
            # Action words
            'go', 'open', 'show', 'navigate', 'switch', 'take'
        ]
        
        # Check if any relevant keywords are present
        words = normalized.split()
        for word in words:
            if any(keyword in word for keyword in relevant_keywords):
                return True
        
        return False
    
    def parse_command(self, command_text: str) -> Dict[str, Any]:
        """Parse voice command and return action details."""
        if not command_text:
            return {"action": "unknown", "target": "", "parameters": {}}

        normalized = self._normalize_command(command_text)
        
        # Navigation commands - all case insensitive with flexible matching
        navigation_patterns = [
            # Snapshot Curator variations
            {
                "keywords": ["curator", "snapshot curator", "snap shot curator", "curator page", "snapshot", "snap shot"],
                "target": "Snapshot Curator"
            },
            # Comparison & AI Analysis variations  
            {
                "keywords": ["comparison", "ai analysis", "snapshot comparison", "compare", "analysis", "ai"],
                "target": "🔍 Snapshot Comparison & AI Analysis"
            },
            # LLM Comparison Tool variations
            {
                "keywords": ["llm", "llm comparison", "llm tool", "llm powered", "language model"],
                "target": "🤖 LLM-Powered Snapshots Comparison Tool"
            },
            # Hotspot Viewer variations
            {
                "keywords": ["hotspot", "tree", "viewer", "hotspot viewer", "tree viewer", "tree view"],
                "target": "🌳 Snapshot Hotspot Viewer"
            }
        ]
        
        # Check navigation commands with flexible matching
        for pattern in navigation_patterns:
            for keyword in pattern["keywords"]:
                if keyword in normalized:
                    return {
                        "action": "navigate",
                        "target": pattern["target"]
                    }
        
        # File operation commands with flexible matching
        file_operations = [
            {
                "keywords": ["upload", "load", "select file", "choose file", "load file"],
                "action": "upload_file",
                "target": "demo_csv",
                "parameters": {"file_path": r"demo_data\input files\raw csv files\Before_AddLibraryDevice1000Pins.csv"}
            },
            {
                "keywords": ["split", "divide", "process", "split file", "split csv", "process file"],
                "action": "split_csv", 
                "target": "current_file"
            }
        ]
        
        for operation in file_operations:
            for keyword in operation["keywords"]:
                if keyword in normalized:
                    result = {
                        "action": operation["action"],
                        "target": operation["target"]
                    }
                    if "parameters" in operation:
                        result["parameters"] = operation["parameters"]
                    return result
        
        return {"action": "unknown", "target": normalized, "parameters": {}}
    
    def listen_for_command(self, timeout: int = 5) -> Optional[str]:
        """Listen for a voice command with timeout."""
        if not self.microphone or not self.recognizer or not sr:
            return None
        
        try:
            with self.microphone as source:
                # Listen for audio with timeout
                audio = self.recognizer.listen(source, timeout=timeout, phrase_time_limit=10)
            
            # Recognize speech using Google Speech Recognition
            command_text = self.recognizer.recognize_google(audio)
            
            # Check if the command is relevant before processing
            if not self._is_relevant_command(command_text):
                return None  # Ignore irrelevant speech
            
            # Store in history
            self.command_history.append({
                "timestamp": time.time(),
                "command": command_text,
                "status": "recognized"
            })
            
            return command_text
            
        except sr.WaitTimeoutError:
            return None
        except sr.UnknownValueError:
            return None  # Don't show warning for unclear speech in continuous mode
        except sr.RequestError as e:
            if not self.continuous_listening:
                st.error(f"Error with speech recognition service: {e}")
            return None
        except Exception as e:
            if not self.continuous_listening:
                st.error(f"Unexpected error during voice recognition: {e}")
            return None
    
    def continuous_listen(self) -> Optional[str]:
        """Continuous listening mode that filters relevant commands."""
        if not self.microphone or not self.recognizer or not sr:
            return None
        
        self.continuous_listening = True
        
        try:
            with self.microphone as source:
                # Shorter timeout for continuous listening
                audio = self.recognizer.listen(source, timeout=2, phrase_time_limit=8)
            
            # Recognize speech
            command_text = self.recognizer.recognize_google(audio)
            
            # Only process if relevant
            if self._is_relevant_command(command_text):
                # Store in history
                self.command_history.append({
                    "timestamp": time.time(), 
                    "command": command_text,
                    "status": "recognized"
                })
                return command_text
            
            return None  # Ignore irrelevant speech
            
        except (sr.WaitTimeoutError, sr.UnknownValueError):
            return None  # Silent fail for continuous listening
        except sr.RequestError as e:
            st.error(f"Speech recognition service error: {e}")
            return None
        except Exception as e:
            st.error(f"Unexpected error in continuous listening: {e}")
            return None
        finally:
            self.continuous_listening = False
    
    def execute_command(self, command_dict: Dict[str, Any]) -> bool:
        """Execute a parsed voice command."""
        if not command_dict or command_dict["action"] == "unknown":
            return False

        action = command_dict["action"]
        target = command_dict["target"]

        try:
            if action == "navigate":
                # Store navigation request in session state instead of rerunning
                st.session_state.voice_navigation_request = target
                st.write(f"DEBUG: Voice handler stored navigation target = '{target}'")  # Debug
                st.write(f"DEBUG: Session state after storing = {list(st.session_state.keys())}")  # Debug
                st.success(f"🎤 Navigating to: {target}")
                # Force rerun so main app can process the navigation request
                st.rerun()
                return True
            
            elif action == "upload_file":
                # Handle file upload
                file_path = command_dict["parameters"].get("file_path", "")
                if file_path:
                    abs_path = os.path.join(os.getcwd(), file_path)
                    if os.path.exists(abs_path):
                        # Store file path in session state for auto-loading
                        st.session_state.voice_upload_file = abs_path
                        st.success(f"🎤 Loading file: {os.path.basename(abs_path)}")
                        # Don't rerun for file operations to preserve uploaded file state
                        return True
                    else:
                        st.error(f"File not found: {file_path}")
            
            elif action == "split_csv":
                # Trigger CSV splitting - file content will be preserved in session state
                st.session_state.voice_split_csv = True
                st.success("🎤 Splitting CSV file...")
                # Don't rerun for file operations to preserve uploaded file state
                return True
            
        except Exception as e:
            st.error(f"Error executing command: {e}")
        
        return False
    
    def get_command_suggestions(self) -> list:
        """Get list of available voice commands."""
        return [
            "Curator / Snapshot Curator",
            "Comparison / AI Analysis", 
            "LLM / LLM Tool",
            "Hotspot / Tree View",
            "Upload / Load File (loads demo CSV)",
            "Split / Process File (splits loaded CSV)"
        ]
    
    def get_command_history(self) -> list:
        """Get recent command history."""
        return self.command_history[-10:]  # Return last 10 commands


class VoiceUI:
    """Voice User Interface components for Streamlit."""
    
    def __init__(self, voice_handler: VoiceCommandHandler):
        """Initialize voice UI components."""
        self.voice_handler = voice_handler
        
        # Initialize session state
        if "voice_enabled" not in st.session_state:
            st.session_state.voice_enabled = False
        if "voice_listening" not in st.session_state:
            st.session_state.voice_listening = False
        if "voice_continuous_mode" not in st.session_state:
            st.session_state.voice_continuous_mode = False
        if "voice_last_command" not in st.session_state:
            st.session_state.voice_last_command = ""
    
    def render_voice_controls(self):
        """Render voice control interface in sidebar."""
        st.sidebar.markdown("---")
        st.sidebar.subheader("🎤 Voice Commands")
        
        # Voice enable/disable toggle
        voice_enabled = st.sidebar.checkbox(
            "Enable Voice Control",
            value=st.session_state.voice_enabled,
            help="Enable voice commands for hands-free operation"
        )
        st.session_state.voice_enabled = voice_enabled
        
        if not voice_enabled:
            st.sidebar.info("Voice control is disabled")
            return
        
        if not self.voice_handler.microphone:
            st.sidebar.error("🎤 Microphone not available. Please check your audio settings.")
            return
        
        # Voice command button
        col1, col2 = st.sidebar.columns(2)
        
        with col1:
            if not st.session_state.voice_continuous_mode:
                if st.button("🎤 Listen", key="voice_listen_btn", help="Click to listen for voice command"):
                    self._handle_voice_command()
            else:
                if st.button("⏹️ Stop", key="voice_stop_btn", help="Stop continuous listening", type="secondary"):
                    st.session_state.voice_continuous_mode = False
                    st.session_state.voice_listening = False
        
        with col2:
            if not st.session_state.voice_continuous_mode:
                if st.button("🔄 Continuous", key="voice_continuous_btn", help="Start continuous listening mode"):
                    st.session_state.voice_continuous_mode = True
                    st.session_state.voice_listening = True
        
        # Help button
        if st.sidebar.button("❓ Help", key="voice_help_btn", help="Show available commands"):
            self._show_voice_help()
        
        # Handle continuous listening
        if st.session_state.voice_continuous_mode:
            # Use a placeholder to show continuous listening status
            st.sidebar.info("🔴 Continuous listening active...")
            
            # Simple approach: just handle one listen cycle per page load
            # User can manually refresh or we'll auto-refresh on command
            self._handle_continuous_listening()
        
        # Show last command
        if st.session_state.voice_last_command:
            st.sidebar.success(f"Last command: {st.session_state.voice_last_command}")
        
        # Show current status
        if st.session_state.voice_listening and not st.session_state.voice_continuous_mode:
            st.sidebar.info("🔴 Listening...")
    
    def _handle_voice_command(self):
        """Handle voice command processing."""
        st.session_state.voice_listening = True
        
        with st.sidebar:
            with st.spinner("🎤 Listening for command..."):
                command_text = self.voice_handler.listen_for_command(timeout=10)
        
        st.session_state.voice_listening = False
        
        if command_text:
            st.session_state.voice_last_command = command_text
            st.sidebar.info(f"Heard: '{command_text}'")
            
            # Parse and execute command
            command_dict = self.voice_handler.parse_command(command_text)
            
            if command_dict["action"] != "unknown":
                success = self.voice_handler.execute_command(command_dict)
                if not success:
                    st.sidebar.warning("Command recognized but could not be executed")
            else:
                st.sidebar.warning("Command not recognized. Try one of the suggested commands.")
        else:
            st.sidebar.warning("No command detected. Please try again.")
    
    def _handle_continuous_listening(self):
        """Handle continuous listening mode."""
        if not self.voice_handler.microphone or not st.session_state.voice_continuous_mode:
            return
        
        # Only listen if we're in continuous mode
        try:
            # Try to get a command (non-blocking)
            command_text = self.voice_handler.continuous_listen()
            
            if command_text:
                st.session_state.voice_last_command = command_text
                st.sidebar.info(f"Heard: '{command_text}'")
                
                # Parse and execute command
                command_dict = self.voice_handler.parse_command(command_text)
                
                if command_dict["action"] != "unknown":
                    success = self.voice_handler.execute_command(command_dict)
                    if not success:
                        st.sidebar.warning("Command recognized but could not be executed")
                    # Don't rerun after successful command - let the main app handle the UI updates
                    return  # Exit continuous listening after successful command
                else:
                    st.sidebar.warning(f"Command not recognized: '{command_text}'")
                    # Continue listening for valid commands
                    time.sleep(0.5)
            else:
                # No command detected, continue listening without rerunning
                time.sleep(1)
        
        except Exception as e:
            st.sidebar.error(f"Continuous listening error: {e}")
            st.session_state.voice_continuous_mode = False
    
    def _show_voice_help(self):
        """Show available voice commands."""
        st.sidebar.markdown("### 🎤 Available Voice Commands:")
        
        commands = self.voice_handler.get_command_suggestions()
        for cmd in commands:
            st.sidebar.markdown(f"• *{cmd}*")
        
        st.sidebar.markdown("### 📝 Tips:")
        st.sidebar.markdown("""
        - **🎤 Listen**: One-time command recognition
        - **🔄 Continuous**: Keep listening until stopped  
        - Speak naturally - case doesn't matter
        - Use short commands like "curator", "upload", "split"
        - Upload and split are separate operations
        - Only relevant commands are processed
        """)
    
    def handle_auto_file_upload(self) -> Optional[str]:
        """Handle automatic file upload triggered by voice command."""
        if "voice_upload_file" in st.session_state:
            file_path = st.session_state.voice_upload_file
            del st.session_state.voice_upload_file  # Clear the flag
            return file_path
        return None
    
    def handle_auto_csv_split(self) -> bool:
        """Handle automatic CSV split triggered by voice command."""
        if "voice_split_csv" in st.session_state:
            del st.session_state.voice_split_csv  # Clear the flag
            return True
        return False