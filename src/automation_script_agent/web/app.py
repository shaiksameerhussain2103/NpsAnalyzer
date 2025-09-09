"""
Flask application for the automation script agent web UI.
"""

import os
from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
from automation_script_agent.core.agent import AutomationAgent
from automation_script_agent.core.config import Config


def create_app(config=None):
    """Create and configure the Flask application."""
    app = Flask(__name__)
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-key-change-in-production')
    
    # Enable CORS for all domains
    CORS(app)
    
    # Store the automation agent config
    if config:
        app.config['AUTOMATION_CONFIG'] = config
    
    @app.route('/')
    def index():
        """Main page for script generation."""
        return render_template('index.html')
    
    @app.route('/training')
    def training():
        """Training interface page."""
        return render_template('training.html')
    
    @app.route('/api/generate', methods=['POST'])
    def generate_script():
        """API endpoint to generate automation scripts."""
        try:
            data = request.json or {}
            input_text = data.get('input', '')
            
            if not input_text.strip():
                return jsonify({'error': 'Input text is required'}), 400
            
            # For now, return a mock response since conversion features aren't fully implemented
            # This demonstrates the expected format
            text_format = f"""1. Initialize automation environment
2. Process input: {input_text}
3. Execute automation steps
4. Validate results
5. Complete automation workflow"""
            
            csv_format = f'"H","setup","Environment","initialize","1","default"\\n"R","action","Processor","process","2","{input_text}","standard"\\n"R","validation","Validator","verify","0"\\n"R","cleanup","Environment","cleanup","0"'
            
            return jsonify({
                'text_format': text_format,
                'csv_format': csv_format,
                'validation_status': 'valid',
                'message': 'Script generated successfully'
            })
            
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
            if config:
                return jsonify({
                    'status': 'healthy',
                    'environment': config.environment,
                    'debug_mode': config.debug,
                    'total_tasks': len(config.tasks),
                    'enabled_tasks': len(config.get_enabled_tasks()),
                    'message': 'Automation agent is running'
                })
            else:
                return jsonify({
                    'status': 'healthy',
                    'environment': 'development',
                    'debug_mode': True,
                    'message': 'Web UI is running in standalone mode'
                })
                
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    
    @app.route('/api/health')
    def health_check():
        """Health check endpoint."""
        return jsonify({
            'status': 'healthy',
            'service': 'automation-script-agent-web-ui',
            'version': '1.0.0'
        })
    
    return app
