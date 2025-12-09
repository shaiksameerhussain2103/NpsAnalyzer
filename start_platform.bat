@echo off
echo Activating virtual environment...
call venv\Scripts\activate.bat

echo Starting Streamlit app...
echo The app will be available at http://localhost:8501
echo Press Ctrl+C to stop the server
streamlit run src\streamlit_app.py --server.headless=true
