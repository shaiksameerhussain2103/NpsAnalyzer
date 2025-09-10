# Automation Script Agent

A production-grade automation script agent built with Python that converts plain English descriptions into structured automation scripts in CSV format. Each CSV entry represents a call to an automation function with corresponding Java code implementation.

## 🎯 Purpose

The Automation Script Agent bridges the gap between natural language descriptions and executable automation workflows by:

- **Converting Plain English to CSV Scripts**: Transform human-readable automation requirements into structured CSV format
- **Interactive UI Generation**: Provide a user-friendly web interface for inputting plain English and generating automation scripts
- **Dual Output Format**: Generate automation scripts in both human-readable text and executable CSV formats
- **Semantic Learning System**: Train the agent using vector database to learn from user-provided examples
- **Smart Recommendations**: Use semantic search to suggest similar automation scripts for similar plain English inputs
- **Generating RegTests (Automation Scripts)**: Create comprehensive test scripts that can execute multiple automation procedures
- **Supporting RegProcs (Sub-procedures)**: Enable modular automation by calling other test scripts and procedures
- **Mapping to Existing Java Functions**: Each CSV entry corresponds to actual Java methods that exist in the auto_src directory of the mainline source code repository
- **Validating Implementation Existence**: Ensure all referenced classes, methods, and parameter counts match actual Java implementations
- **Hierarchical Test Organization**: Support nested execution of automation scripts for complex workflows
- **Standardized Format**: Generate consistent, executable automation scripts that can be processed by automation engines

---

## 🚀 Features

### Core Functionality

- **Interactive Web UI**: User-friendly web interface for automation script generation and training
- **Dual Output Generation**: Generate automation scripts in both text and CSV formats
- **Vector Database Training**: Train the agent with user-provided examples for improved accuracy
- **Semantic Search**: Find similar automation scripts based on semantic similarity of plain English inputs
- **Real-time Feedback**: Interactive UI allows immediate script generation and validation

### Natural Language Processing

- **Natural Language Processing**: Parse and understand plain English automation requirements
- **CSV Script Generation**: Create structured automation scripts in CSV format (RegTests)
- **Multi-Script Orchestration**: Generate RegTests that can call and execute multiple RegProcs
- **Context Understanding**: Learn from user feedback and training examples to improve generation accuracy

### Java Integration & Validation

- **Java Implementation Validation**: Verify that all referenced Java classes, methods, and parameters exist in auto_src
- **Source Code Integration**: Map automation functions to actual implementations in the mainline repository
- **Parameter Count Validation**: Ensure method signatures match the specified parameter counts
- **Package Path Verification**: Validate that package paths correspond to actual directory structures in auto_src

### System Architecture

- **Hierarchical Execution**: Support nested automation workflows and procedure calls
- **Modular Test Design**: Enable reusable automation procedures and sub-scripts
- **Modular Architecture**: Clean, maintainable code following SOLID principles
- **Configuration Management**: YAML-based configuration with environment variable support
- **Comprehensive Logging**: Structured logging with multiple output formats
- **CLI Interface**: User-friendly command-line interface with rich output
- **Type Safety**: Full type annotations with mypy support
- **Testing**: Comprehensive test suite with coverage reporting
- **Code Quality**: Pre-commit hooks, linting, and formatting
- **Production Ready**: Docker support, health checks, and monitoring

---

## 🔄 Automation Script Generation Workflow

The automation agent follows a systematic 4-step intelligent workflow that leverages both trained data and auto_src validation to convert plain English input into validated automation scripts:

### Step 1: 🔧 Configure auto_src Path
- **Purpose**: Establish connection to Java automation functions repository
- **Process**:
  - Agent locates and validates the auto_src directory containing Java automation functions
  - Scans directory structure to discover available packages, classes, and methods
  - Builds internal index of automation functions with method signatures and parameters
  - Verifies directory accessibility and proper Java source structure
  - Creates searchable catalog of all available automation methods
- **Output**: Validated auto_src configuration with comprehensive method discovery index

### Step 2: 🔍 Semantic Search in Vector Database
- **Purpose**: Leverage trained data to find similar automation scripts
- **Process**:
  - **Vector Embedding**: Convert user's plain English input into vector embedding
  - **Similarity Search**: Query ChromaDB vector database for semantically similar inputs
  - **Threshold Filtering**: Apply similarity threshold (default: 0.8) to find relevant matches
  - **Training Data Retrieval**: Extract corresponding automation scripts from matched examples
  - **Confidence Assessment**: Evaluate confidence score of semantic matches
- **Decision Branch**:
  - **✅ If High-Confidence Match Found**: Proceed to Step 3A (Use Trained Script)
  - **❌ If No Match Found**: Proceed to Step 3B (Generate from auto_src)

### Step 3A: 📋 Generate Script from Trained Data (High Confidence Path)
- **Purpose**: Use learned patterns from training data for script generation
- **Process**:
  - **Template Adaptation**: Adapt found automation script template to current input
  - **Parameter Substitution**: Replace template parameters with context-specific values
  - **Validation Check**: Verify adapted script against current auto_src index
  - **Confidence Verification**: Ensure generated script maintains logical consistency
- **Output**: Automation script based on learned patterns
- **Next**: Proceed to Step 4 (Final Validation)

### Step 3B: 🧠 Generate Script from auto_src Analysis (Discovery Path)
- **Purpose**: Create new automation script by analyzing auto_src contents and user intent
- **Process**:
  - **Natural Language Processing**: Parse user input to identify automation actions
  - **Intent Recognition**: Understand context and sequence of required actions
  - **auto_src Method Mapping**: 
    - Map actions to available packages, classes, and methods in auto_src
    - Use semantic matching against method names and class purposes
    - Apply naming convention patterns (ButtonHandler, TextInputHandler, etc.)
    - Consider method signatures and parameter requirements
  - **Entry Generation**: Create CSV entries with proper format:
    - Entry type determination (`R`, `H`, `C`)
    - Package path selection from auto_src structure
    - Class name matching from discovered classes
    - Method name selection from available methods
    - Parameter count validation against method signatures
  - **Logical Validation**: Ensure entries are semantically correct and meet user expectations
  - **Iterative Refinement**: Re-think and regenerate entries until they are valid:
    - ❌ **Invalid Entry**: Analyze failure reason (missing class, wrong method, parameter mismatch)
    - 🔄 **Re-generation**: Apply alternative patterns, fuzzy matching, or similar methods
    - ✅ **Valid Entry**: Confirmed against auto_src structure and logical consistency
- **Output**: Newly generated automation script entries validated against auto_src

### Step 4: 🎯 Final Validation and Output Generation
- **Purpose**: Produce final validated automation script with comprehensive validation
- **Process**:
  - **Cross-Validation**: Final check of all entries against auto_src repository
  - **Logical Consistency**: Verify script flow and action sequences make sense
  - **Completeness Check**: Ensure all user requirements are addressed
  - **Quality Assurance**: Validate parameter types, counts, and semantic correctness
  - **Dual Format Generation**: 
    - **CSV Format**: Executable automation script for automation engines
    - **Text Format**: Human-readable step-by-step instructions
  - **Metadata Addition**: Include validation status, confidence scores, and source information
- **Output**: 
  - ✅ **Validated CSV Script**: Ready for execution
  - 📄 **Human-Readable Format**: Clear step-by-step instructions
  - 📊 **Validation Report**: Confidence scores, source (trained vs. generated), and validation status

### 🔍 Example Workflow Execution

```
Input: "Login to admin panel and navigate to dashboard"

Step 1: auto_src configured → 156 methods discovered in repository

Step 2: Semantic search → Query vector DB for similar "login" + "navigate" patterns
  Result: 🔍 Found match (85% confidence): "Admin login and dashboard navigation"
  
Step 3A: Use trained pattern → 
  Template: "R","auth","LoginHandler","authenticateAdmin","2","{user}","{pass}"
           "R","nav","DashboardHandler","navigateToDashboard","0"
  Adapted: "R","auth","LoginHandler","authenticateAdmin","2","admin","password"
           "R","nav","DashboardHandler","navigateToDashboard","0"

Step 4: Final validation → ✅ All entries validated against auto_src
  Output: CSV + Text format generated with 95% confidence score
```

**Alternative Flow (No Semantic Match):**
```
Input: "Upload file and verify upload status"

Step 1: auto_src configured → 156 methods discovered

Step 2: Semantic search → ❌ No high-confidence matches found (highest: 45%)

Step 3B: Generate from auto_src →
  Analysis: "upload file" → FileHandler.uploadFile() + "verify status" → ValidationUtils.verifyUpload()
  Generated: "R","file","FileHandler","uploadFile","2","{filepath}","{destination}"
            "R","validation","ValidationUtils","verifyUpload","1","{filename}"
  Validation: ✅ Both methods exist in auto_src with correct signatures

Step 4: Final output → CSV + Text format with auto_src validation confidence
```
- **Process**:
  - **CSV Script Generation**: Combine all validated entries into complete CSV automation script
  - **Text Format Generation**: Create human-readable step-by-step instructions
  - **Validation Summary**: Provide validation status and confidence scores
  - **Error Reporting**: Document any unresolved issues or manual review requirements
  - **Metadata Addition**: Include generation timestamp, validation status, and auto_src reference
- **Output**: 
  - **CSV Format**: Executable automation script ready for automation engine
  - **Text Format**: Human-readable automation steps
  - **Validation Report**: Summary of validation results and any issues

### 🔍 Example Process Flow

```
Input: "Login to admin panel and navigate to dashboard"

Step 1: auto_src configured → 156 methods discovered
Step 2: Mapped to → 
  - Action 1: "ui.LoginHandler.authenticateUser(2)" 
  - Action 2: "navigation.PageHandler.navigateTo(1)"
Step 3: Generated entries →
  - "R","ui","LoginHandler","authenticateUser","2","admin","password"
  - "R","navigation","PageHandler","navigateTo","1","dashboard"
Step 4: Validation → ❌ LoginHandler.authenticateUser not found
Step 5: Re-generated → "R","ui","AuthenticationHandler","login","2","admin","password"
Step 6: Final output → ✅ Validated CSV + Text format generated
```

## 📋 Requirements

- Python 3.9 or higher
- pip or pipenv for dependency management

---

## 🛠️ Installation

### Development Setup

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd automation-script-agent
   ```

2. **Create and activate virtual environment**:
   ```bash
   # Windows (PowerShell)
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   
   # Linux/macOS
   python -m venv venv
   source venv/bin/activate
   ```

3. **Install dependencies**:
   ```bash
   # Upgrade pip first
   python -m pip install --upgrade pip
   
   # Install core dependencies
   pip install click>=8.1.0 pydantic>=2.0.0 python-dotenv>=1.0.0 requests>=2.31.0 rich>=13.0.0 pyyaml>=6.0
   
   # Install web UI dependencies
   pip install flask>=2.3.0 flask-cors>=4.0.0 jinja2>=3.1.0
   
   # Install vector database and ML dependencies
   pip install chromadb>=0.4.0 sentence-transformers>=2.2.0 numpy>=1.24.0 scikit-learn>=1.3.0
   
   # Install development dependencies
   pip install pytest>=7.0.0 pytest-cov>=4.0.0 black>=23.0.0 isort>=5.12.0 flake8>=6.0.0 mypy>=1.0.0
   
   # Install in editable mode
   pip install -e .
   ```

4. **Initialize vector database**:
   ```bash
   # Initialize vector database for training
   automation-agent init-vector-db --config config/development.yaml
   
   # Optional: Load sample training data
   automation-agent load-sample-training --file examples/sample_training.json
   ```

5. **Verify installation**:
   ```bash
   automation-agent --help
   
   # Test web UI startup
   automation-agent web-ui --test-mode
   ```

5. **Run initial setup and tests**:
   ```bash
   # Generate sample config
   automation-agent init-config sample_config.yaml --environment development
   
   # Start web UI for testing
   automation-agent web-ui --host localhost --port 8080 --config config/development.yaml
   
   # In another terminal, test CLI conversion
   automation-agent --config config/development.yaml convert --input "Login to application"
   
   # Test training functionality
   automation-agent train --input "Logout" --expected-csv '"R","ui","Button","click","1","#logout"' --test-mode
   
   # Check system status
   automation-agent --config config/development.yaml status
   
   # Run health check including vector database
   automation-agent --config config/development.yaml health --check-vector-db
   ```

### Production Installation

```bash
pip install automation-script-agent
```

---

## 🚀 Usage

### 1. Web UI Interface (Primary Method)

#### Script Generation
1. **Access the Web UI**:
   ```bash
   automation-agent web-ui --host localhost --port 8080
   ```

2. **Configure auto_src Path (Required for Validation)**:
   - **Via Command Line**: Start the web UI with auto_src path
     ```bash
     automation-agent web-ui --host localhost --port 8080 --auto-src ./path/to/auto_src
     ```
   - **Via Web Interface**: Use the settings panel in the UI to configure the path
     - Navigate to "Settings" section in the web UI
     - Enter the path to your auto_src directory containing Java automation functions
     - Click "Validate Path" to verify the directory structure
     - Save configuration for future sessions

3. **Generate Automation Scripts**:
   - Navigate to `http://localhost:8080` in your browser
   - Ensure auto_src path is configured (green indicator in status bar)
   - Enter plain English description in the input field
   - Click "Generate Script" button
   - View generated automation script in both text and CSV formats
   - Real-time validation shows which Java methods exist in your auto_src
   - Download scripts or copy to clipboard

#### auto_src Path Configuration

The automation agent requires access to your Java automation functions directory (`auto_src`) to validate generated CSV scripts against actual implementations.

**Configuration Methods:**

1. **Command Line (Recommended)**:
   ```bash
   # Start with auto_src path
   automation-agent web-ui --auto-src /path/to/your/auto_src --host localhost --port 8080
   
   # Example with relative path
   automation-agent web-ui --auto-src ./automation/auto_src --port 8080
   
   # Example with absolute path
   automation-agent web-ui --auto-src C:\projects\automation\auto_src --port 8080
   ```

2. **Web UI Settings Panel with Windows File Browser**:
   - Navigate to the "Settings" tab in the web interface
   - **Option 1: Manual Path Entry**:
     - Enter your auto_src directory path in the "Java Source Path" field
     - Examples: `C:\projects\automation\auto_src` or `D:\workspace\my-project\auto_src`
   - **Option 2: Windows Browse Functionality**:
     - Click "Browse Folder" button to open Windows file explorer
     - Navigate through your file system using familiar Windows interface
     - Select the directory containing your Java automation functions
     - The selected path will automatically populate the "Java Source Path" field
   - **Path Validation**:
     - Click "Validate Path" to verify directory structure and scan for Java files
     - Real-time feedback shows discovered packages and methods
   - **Save Configuration**:
     - Click "Save Settings" for persistent storage across sessions
     - Configuration is saved locally in browser storage and optionally to config file

   **Windows Browse Features:**
   - 📁 **Native File Explorer**: Uses Windows system file dialog
   - 🔍 **Quick Access**: Access recent folders, desktop, documents
   - 🗂️ **Network Drives**: Browse mapped network drives and UNC paths
   - ⌨️ **Keyboard Shortcuts**: Standard Windows navigation (Ctrl+C, Ctrl+V for paths)
   - 📋 **Path Copy/Paste**: Copy paths from Windows Explorer and paste into path field

3. **Configuration File**:
   ```yaml
   # config/development.yaml
   java_validation:
     auto_src_path: "./path/to/auto_src"
     enable_validation: true
     strict_mode: true
   ```

**Path Validation:**
- ✅ **Valid Structure**: Directory contains Java packages and classes
- ✅ **Method Discovery**: Agent can scan and index available automation methods  
- ⚠️ **Warnings**: Missing packages or classes for generated CSV entries
- ❌ **Invalid Path**: Directory doesn't exist or lacks proper structure

**Status Indicators in UI:**
- 🟢 **Connected**: auto_src path configured and validated
- 🟡 **Warning**: Path configured but some validation issues
- 🔴 **Disconnected**: No auto_src path configured or invalid path

**Windows-Specific Path Configuration:**

The web UI provides enhanced Windows integration for easy auto_src path selection:

1. **Native File Dialog Integration**:
   ```
   Settings → Java Source Path → "Browse Folder" → Windows File Explorer
   - Supports all Windows path formats (C:\, D:\, \\server\share)
   - Integrated with Windows Quick Access for recent folders
   - Supports long file names and Unicode characters
   ```

2. **Windows Path Formats Supported**:
   - **Local Drives**: `C:\Projects\automation\auto_src`
   - **Network UNC Paths**: `\\server\shared\automation\auto_src`
   - **Mapped Drives**: `Z:\automation\auto_src`
   - **Relative Paths**: `.\auto_src` or `..\shared\auto_src`

3. **Windows Explorer Integration**:
   - **Drag & Drop**: Drag folders directly from Windows Explorer
   - **Copy/Paste Paths**: Right-click folder → "Copy as path" → Paste in UI
   - **Send To**: Add "Send to Automation Agent" in Windows context menu
   - **Recent Items**: Access Windows Jump Lists for recently used folders

4. **Windows-Specific Features**:
   - **File Association**: Associate .java files with validation scanning
   - **Context Menu**: Right-click auto_src folders for quick configuration
   - **System Integration**: Windows notifications for validation status
   - **Shortcut Support**: Create desktop shortcuts for common auto_src paths

#### Training the Agent
1. **Access Training Interface**:
   - Navigate to the "Training" section in the web UI
   - Input plain English description
   - Provide the expected automation script (text or CSV format)
   - Click "Train Agent" to add the example to vector database
   - View training history and examples

#### Windows Path Configuration Troubleshooting

**Common Windows Path Issues and Solutions:**

1. **Permission Issues**:
   ```
   ❌ Error: "Access denied to auto_src directory"
   ✅ Solution: 
   - Run browser as Administrator, or
   - Move auto_src to user directory (C:\Users\%USERNAME%\Documents\)
   - Check folder permissions: Right-click → Properties → Security
   ```

2. **Long Path Support**:
   ```
   ❌ Error: "Path too long" (>260 characters)
   ✅ Solution:
   - Enable long path support: gpedit.msc → Computer Configuration → 
     Administrative Templates → System → Filesystem → Enable Win32 long paths
   - Use shorter folder names or move auto_src closer to drive root
   ```

3. **Network Drive Issues**:
   ```
   ❌ Error: "Cannot access network path \\server\share\auto_src"
   ✅ Solution:
   - Verify network connectivity: ping server
   - Map network drive: net use Z: \\server\share
   - Use mapped drive path: Z:\auto_src
   - Check VPN connection if accessing remote servers
   ```

4. **Special Characters in Paths**:
   ```
   ❌ Error: "Invalid characters in path"
   ✅ Solution:
   - Avoid: < > : " | ? * characters in folder names
   - Use underscore instead of spaces: auto_src instead of "auto src"
   - Ensure Unicode support for international characters
   ```

### 2. Command Line Interface

```bash
# Basic usage - convert plain English to CSV automation script
automation-agent --help

# Convert natural language description to CSV script with validation
automation-agent convert --input "Run the login procedure and then execute validation tests" --validate-java

# Generate RegTest with source code validation against auto_src
automation-agent convert --input-file workflow_requirements.txt --output MainTestSuite.csv --auto-src-path ./auto_src

# Start web UI server
automation-agent web-ui --port 8080 --auto-src ./auto_src

# Train the agent from command line
automation-agent train --input "Login to application" --expected-script "./examples/login_script.csv" --format csv

# Convert with validation and custom script execution patterns
automation-agent convert --input "Execute smoke tests, then full regression suite" --validate-implementation --java-src ./auto_src

# Run with configuration file
automation-agent --config config/production.yaml convert --input "Open browser, navigate to website"

# Generate with verbose output showing mapping decisions
automation-agent --log-level DEBUG convert --input "Fill form fields and submit"

# Convert complex workflow
automation-agent convert --input "Initialize Chrome browser, login with admin credentials, navigate to reports section"
```

### Web UI Features

#### Script Generation Interface
- **Input Panel**: Large text area for entering plain English descriptions
- **auto_src Path Selector**: Configure Java source directory for validation
- **Path Status Indicator**: Real-time validation status of auto_src directory
- **Generate Button**: Convert input to automation scripts with validation
- **Dual Output Display**: 
  - **Text Format**: Human-readable automation steps
  - **CSV Format**: Executable automation script with validation markers
- **Validation Panel**: Shows which Java methods exist/missing in auto_src
- **Download Options**: Save scripts as `.txt` or `.csv` files
- **Copy to Clipboard**: Quick copy functionality for both formats

#### Settings & Configuration Interface
- **auto_src Path Configuration**:
  - **Manual Path Input**: Text field for direct path entry with auto-completion
  - **Windows File Browser Integration**: Native Windows folder selection dialog
  - **Recent Paths**: Dropdown with recently used auto_src directories
  - **Path Validation Button**: Real-time verification with detailed feedback
- **File Browser Features**:
  - **Native Windows Dialog**: Uses system file picker for familiar experience
  - **Network Drive Support**: Browse UNC paths and mapped drives
  - **Path History**: Remembers last 10 selected directories
  - **Quick Access Integration**: Access Windows Quick Access folders
  - **Drag & Drop Support**: Drag folders from Windows Explorer into path field
- **Validation & Discovery**:
  - **Real-time Scanning**: Automatic detection of Java packages and classes
  - **Method Indexing**: Comprehensive cataloging of available automation methods
  - **Dependency Analysis**: Shows package dependencies and inheritance
  - **Validation Settings**: Configure strict/lenient validation modes
- **Configuration Management**:
  - **Auto-Save**: Automatically saves valid configurations
  - **Export/Import Settings**: Save and load configuration for different projects
  - **Environment Profiles**: Switch between development/testing/production paths

#### Training Interface
- **Training Input**: Enter plain English for training examples
- **Expected Output**: Provide correct automation script (text or CSV)
- **Training History**: View all training examples and their usage
- **Similarity Search**: Test semantic search with existing training data
- **Vector Database Stats**: Monitor training data size and performance

#### Example Web UI Workflow

#### Example Web UI Workflow

1. **Setup auto_src Path**:
   ```
   # Method 1: Command Line
   automation-agent web-ui --auto-src ./my_project/auto_src --port 8080
   
   # Method 2: UI Configuration with Windows Browse
   1. Navigate to http://localhost:8080
   2. Go to Settings tab
   3. Click "Browse Folder" button
   4. Windows File Explorer opens
   5. Navigate to: C:\Projects\MyAutomation\auto_src
   6. Select folder and click "Select Folder"
   7. Path auto-populates: C:\Projects\MyAutomation\auto_src
   8. Click "Validate Path"
   9. Result: 🟢 Connected - 156 automation methods discovered
   10. Click "Save Settings"
   
   # Method 3: Drag & Drop
   1. Open Windows Explorer
   2. Navigate to your auto_src folder
   3. Drag the folder into the "Java Source Path" field
   4. Path automatically populated and validated
   ```

2. **Generate Script**:
   ```
   Input: "Login with admin credentials and navigate to dashboard"
   
   Text Output:
   1. Initialize web browser
   2. Navigate to login page
   3. Enter username: admin
   4. Enter password: [secure]
   5. Click login button
   6. Wait for dashboard to load
   7. Verify successful login
   
   CSV Output:
   "H","ui","WebDriver","initializeBrowser","1","chrome"
   "R","navigation","PageHandler","navigateToUrl","1","login.html"
   "R","ui","TextInputHandler","enterText","2","#username","admin"
   "R","ui","TextInputHandler","enterText","2","#password","admin123"
   "R","ui","ButtonHandler","clickElement","1","#login-btn"
   "R","logic","ValidationUtilities","waitForElement","2","#dashboard","10"
   "R","logic","ValidationUtilities","verifyLogin","0"
   ```

2. **Train Agent**:
   ```
   Training Input: "Logout from application"
   Expected Script: "R","ui","ButtonHandler","clickElement","1","#logout-btn"
                   "R","logic","ValidationUtilities","verifyLogout","0"
   Result: Added to vector database for future similarity matching
   ```

### CSV Output Format

The generated CSV automation scripts (RegTests) follow this specific structure and can include calls to other scripts (RegProcs):

```csv
"R","logic","LogicUtilities","closeProject","1","Yes"
"H","ui","WebDriver","initializeBrowser","2","chrome","headless"
"R","ui","ButtonHandler","clickElement","2","#login-btn","5"
"R","script","TestRunner","executeRegProc","1","LoginProcedure.csv"
"R","ui","TextInputHandler","enterText","2","#username","admin"
"R","ui","TextInputHandler","enterText","2","#password","secret123"
"C","Execute validation sub-script"
"R","script","TestRunner","executeRegProc","2","ValidationSuite.csv","strict"
"R","ui","ButtonHandler","clickElement","1","#submit-btn"
"R","script","TestRunner","executeRegTest","1","PostLoginTest.csv"
```

**CSV Column Structure:**
1. **Type** (`R`/`H`/`C`): 
   - `R` = Run (execute the automation step)
   - `H` = Header (initialization/setup step)
   - `C` = Comment (documentation line)
2. **Package Path**: Java package/path that must exist in auto_src directory structure
3. **Class Name**: Java class name that must exist in the specified package within auto_src
4. **Method Name**: Java method name that must exist in the specified class
5. **Parameter Count**: Number of parameters that must match the actual method signature
6. **Parameters**: Actual parameter values (one column per parameter)

**Implementation Requirements:**
- All package paths must correspond to actual directories in `auto_src/`
- All class names must exist as `.java` files in the correct package directory
- All method names must be public methods in the specified class
- Parameter counts must exactly match the method signature
- The agent validates existence before generating CSV entries

**Example Java Implementation Structure:**
```
auto_src/
├── logic/
│   └── LogicUtilities.java    // Must contain closeProject(String confirm)
├── ui/
│   ├── ButtonHandler.java     // Must contain clickElement(String selector, String timeout)
│   └── WebDriver.java         // Must contain initializeBrowser(String browser, String mode)
└── script/
    └── TestRunner.java        // Must contain executeRegProc(String scriptPath)
```

**Special Script Execution Methods:**
- `executeRegProc`: Execute another automation procedure (RegProc)
- `executeRegTest`: Execute another complete test script (RegTest)
- `executeScript`: Generic script execution with parameters

### Input to CSV Examples

**Input:** "Close the current project"
**Output:** 
```csv
"R","logic","LogicUtilities","closeProject","1","Yes"
```

**Input:** "Run the login procedure, then execute data validation tests"
**Output:**
```csv
"R","script","TestRunner","executeRegProc","1","LoginProcedure.csv"
"R","script","TestRunner","executeRegTest","1","DataValidationTests.csv"
```

**Input:** "Open Chrome browser in headless mode, run user registration workflow, then execute cleanup procedures"
**Output:**
```csv
"H","ui","WebDriver","initializeBrowser","2","chrome","headless"
"R","script","TestRunner","executeRegProc","1","UserRegistrationWorkflow.csv"
"R","script","TestRunner","executeRegProc","2","CleanupProcedures.csv","full"
```

**Input:** "Execute comprehensive test suite including login, data entry, and reporting tests"
**Output:**
```csv
"C","Comprehensive test suite execution"
"R","script","TestRunner","executeRegTest","1","LoginTests.csv"
"R","script","TestRunner","executeRegTest","1","DataEntryTests.csv"
"R","script","TestRunner","executeRegTest","1","ReportingTests.csv"
"R","script","TestRunner","executeRegProc","1","FinalValidation.csv"
```

### Advanced Examples

**Complex Workflow Input:**
```
"Execute the complete user onboarding test suite: first run login procedures, 
then execute registration workflow, validate user data, run permission tests, 
and finally execute cleanup procedures"
```

**Generated CSV Output (RegTest):**
```csv
"C","Complete user onboarding test suite"
"H","script","TestRunner","initializeTestEnvironment","1","onboarding"
"R","script","TestRunner","executeRegProc","1","LoginProcedures.csv"
"R","script","TestRunner","executeRegProc","1","RegistrationWorkflow.csv"
"R","script","TestRunner","executeRegTest","1","UserDataValidation.csv"
"R","script","TestRunner","executeRegTest","1","PermissionTests.csv"
"R","script","TestRunner","executeRegProc","2","CleanupProcedures.csv","full"
```

**Modular Test Execution Examples:**
- Input: `"Run smoke tests then full regression"` → 
  ```csv
  "R","script","TestRunner","executeRegTest","1","SmokeTests.csv"
  "R","script","TestRunner","executeRegTest","1","FullRegression.csv"
  ```
- Input: `"Execute login procedure with admin credentials"` → 
  ```csv
  "R","script","TestRunner","executeRegProc","2","LoginProcedure.csv","admin"
  ```
- Input: `"Run data validation suite and cleanup"` → 
  ```csv
  "R","script","TestRunner","executeRegTest","1","DataValidationSuite.csv"
  "R","script","TestRunner","executeRegProc","1","CleanupProcedures.csv"
  ```

### Python API

```python
from automation_script_agent import AutomationAgent
from automation_script_agent.config import Config
from automation_script_agent.training import VectorTrainer

# Initialize with configuration and auto_src path
config = Config.from_file("config/production.yaml")
agent = AutomationAgent(config, auto_src_path="./path/to/auto_src")

# Or configure auto_src path dynamically
agent.configure_auto_src_path("/absolute/path/to/auto_src")

# Validate auto_src path and discover methods
validation_result = agent.validate_auto_src_path()
print(f"Auto_src Status: {validation_result.status}")
print(f"Methods Discovered: {len(validation_result.discovered_methods)}")
print(f"Packages Found: {validation_result.packages}")

# 1. Generate automation scripts with dual output
plain_english = """
Execute the login procedure, then run data validation tests, 
and finally execute the cleanup procedures
"""

# Generate both text and CSV formats with validation
result = agent.convert_to_dual_format(
    plain_english, 
    auto_src_path="./auto_src",  # Can override instance setting
    validate_implementation=True
)

print("Text Format:")
print(result.text_format)
print("\nCSV Format:")
print(result.csv_format)

# Save both formats
agent.save_dual_format(result, "automation_script")  # Creates .txt and .csv files

# 2. Train the agent with vector database
trainer = VectorTrainer(config.vector_db_config)

# Add training example
training_input = "Logout from the application"
expected_csv = '"R","ui","ButtonHandler","clickElement","1","#logout-btn"\n"R","logic","ValidationUtilities","verifyLogout","0"'

trainer.add_training_example(
    input_text=training_input,
    expected_output=expected_csv,
    format_type="csv"
)

# Use semantic search for similar inputs
similar_input = "Sign out of the system"
similar_scripts = trainer.find_similar_scripts(similar_input, top_k=3)

print("Similar scripts found:")
for script in similar_scripts:
    print(f"Similarity: {script.similarity_score:.2f}")
    print(f"Input: {script.original_input}")
    print(f"Output: {script.automation_script}")

# Generate script with semantic learning
enhanced_result = agent.convert_with_learning(
    "Sign out of the system",
    use_vector_search=True,
    similarity_threshold=0.8
)

# Web UI server integration
from automation_script_agent.web import WebUIServer

# Start web server
server = WebUIServer(
    agent=agent,
    trainer=trainer,
    host="localhost",
    port=8080,
    auto_src_path="./auto_src"
)

# Run the web UI (non-blocking)
server.start()
print("Web UI available at http://localhost:8080")

# Training API endpoints
@server.route('/api/train', methods=['POST'])
def train_endpoint():
    data = request.json
    trainer.add_training_example(
        input_text=data['input'],
        expected_output=data['expected_output'],
        format_type=data.get('format', 'csv')
    )
    return {"status": "success", "message": "Training example added"}

@server.route('/api/generate', methods=['POST'])
def generate_endpoint():
    data = request.json
    result = agent.convert_to_dual_format(
        data['input'],
        use_vector_search=data.get('use_learning', True)
    )
    return {
        "text_format": result.text_format,
        "csv_format": result.csv_format,
        "validation_status": result.validation_status
    }
```

---

## 📁 Project Structure

```
automation-script-agent/
├── src/
│   └── automation_script_agent/
│       ├── __init__.py
│       ├── cli.py              # Command-line interface
│       ├── core/
│       │   ├── __init__.py
│       │   ├── agent.py        # Main automation agent - converts English to CSV
│       │   ├── config.py       # Configuration management
│       │   └── exceptions.py   # Custom exceptions
│       ├── training/
│       │   └── __init__.py     # Vector database training system
│       ├── web/
│       │   ├── __init__.py
│       │   ├── app.py          # Web UI Flask application
│       │   ├── static/         # CSS, JS, and other static files
│       │   │   ├── css/
│       │   │   ├── js/
│       │   │   └── images/
│       │   └── templates/      # HTML templates
│       │       ├── index.html  # Main script generation page
│       │       ├── training.html # Training interface page
│       │       ├── settings.html # Settings configuration page
│       │       └── base.html   # Base template
│       ├── utils/
│       │   ├── __init__.py
│       │   ├── logging.py      # Logging utilities
│       │   ├── helpers.py      # Helper functions
│       │   ├── java_validator.py # Java source code validation
│       │   └── vector_db.py    # Vector database utilities
│       └── services/
│           ├── __init__.py
│           └── automation.py   # Core automation services
├── tests/
│   ├── __init__.py
│   ├── conftest.py
│   ├── unit/
│   │   ├── test_agent.py
│   │   ├── test_parser.py       # Test natural language parsing
│   │   ├── test_csv_generator.py # Test CSV generation
│   │   ├── test_text_generator.py # Test text format generation
│   │   ├── test_java_mapper.py  # Test Java function mapping
│   │   ├── test_java_validator.py # Test Java implementation validation
│   │   ├── test_source_analyzer.py # Test auto_src analysis
│   │   ├── test_vector_trainer.py # Test vector database training
│   │   ├── test_semantic_search.py # Test semantic similarity search
│   │   └── test_web_routes.py   # Test web UI API routes
│   └── integration/
│       ├── test_cli.py
│       ├── test_vector_db.py    # Test vector database functionality
│       └── test_samples/        # Sample input/output files
│           ├── sample_input.txt
│           ├── expected_output.csv
│           ├── expected_output.txt
│           ├── training_examples.json
│           └── mock_auto_src/   # Mock Java source files for testing
│               ├── logic/
│               │   └── ValidationUtilities.java
│               ├── ui/
│               │   └── ButtonHandler.java
│               └── script/
│                   └── TestRunner.java
├── config/
│   ├── development.yaml
│   ├── production.yaml
│   ├── java_mappings.json       # Default Java class/method mappings
│   ├── action_patterns.json     # NLP patterns for action recognition
│   ├── validation_rules.json    # Java implementation validation rules
│   ├── vector_db_config.json    # Vector database configuration
│   └── web_ui_config.json       # Web UI settings and configurations
├── data/
│   ├── vector_db/              # Vector database storage
│   │   ├── embeddings/
│   │   ├── training_data/
│   │   └── README.md
│   └── training_examples/       # Training example storage
│       ├── csv_examples/
│       ├── text_examples/
│       └── sample_training.json
├── examples/
│   ├── sample_workflows/        # Example plain English inputs
│   │   ├── web_automation.txt
│   │   ├── data_entry.txt
│   │   ├── test_orchestration.txt
│   │   └── multi_script_workflow.txt
│   └── generated_scripts/       # Example generated CSV outputs
│       ├── RegTests/           # Main test scripts (RegTests)
│       │   ├── MainTestSuite.csv
│       │   └── SmokeTests.csv
│       └── RegProcs/          # Procedure scripts (RegProcs)
│           ├── LoginProcedures.csv
│           ├── DataValidation.csv
│           └── CleanupProcedures.csv
├── logs/
│   └── .gitkeep
├── docs/
│   └── README.md
├── scripts/
│   ├── setup.py
│   └── deploy.py
├── .gitignore
├── .pre-commit-config.yaml
├── pyproject.toml
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── README.md
```

---

## 🧠 Vector Database Training System

### Overview

The automation agent uses a vector database to learn from user-provided examples and improve script generation through semantic search. This enables the system to recognize similar automation requirements and suggest appropriate scripts.

### Training Process

1. **Input Collection**: User provides plain English automation requirements
2. **Expected Output**: User provides the correct automation script (text or CSV format)
3. **Embedding Generation**: System creates vector embeddings for the input text
4. **Storage**: Training example stored in vector database with metadata
5. **Similarity Indexing**: New embeddings indexed for fast similarity search

### Semantic Search

When generating new automation scripts, the system:

1. **Query Embedding**: Converts new input to vector embedding
2. **Similarity Search**: Finds most similar training examples in vector database
3. **Threshold Filtering**: Only uses examples above similarity threshold (default: 0.8)
4. **Script Suggestion**: Uses similar examples to guide script generation
5. **Hybrid Generation**: Combines template-based and learned approaches

### Training via Web UI

```javascript
// Example training workflow in web UI
{
    "input": "Logout from the application", 
    "expected_csv": "\"R\",\"ui\",\"ButtonHandler\",\"clickElement\",\"1\",\"#logout-btn\"\n\"R\",\"logic\",\"ValidationUtilities\",\"verifyLogout\",\"0\"",
    "expected_text": "1. Click logout button\n2. Verify user is logged out",
    "tags": ["logout", "authentication", "ui"],
    "difficulty": "easy"
}
```

### Training via CLI

```bash
# Train with CSV format
automation-agent train \
    --input "Login to admin panel" \
    --expected-csv "./examples/admin_login.csv" \
    --tags "login,admin,authentication"

# Train with text format
automation-agent train \
    --input "Generate monthly report" \
    --expected-text "./examples/monthly_report.txt" \
    --format text

# Batch training from file
automation-agent train-batch --training-file ./training_data.json

# View training statistics
automation-agent training-stats

# Test semantic search
automation-agent search-similar --input "Sign out of system" --top-k 5
```

### Vector Database Configuration

```json
{
    "vector_db": {
        "provider": "chroma",  // Options: chroma, pinecone, weaviate
        "embedding_model": "sentence-transformers/all-MiniLM-L6-v2",
        "dimension": 384,
        "similarity_metric": "cosine",
        "index_type": "flat",
        "storage_path": "./data/vector_db",
        "collection_name": "automation_scripts"
    },
    "training": {
        "similarity_threshold": 0.8,
        "max_similar_examples": 5,
        "learning_rate": 0.001,
        "batch_size": 32,
        "enable_fine_tuning": true
    },
    "semantic_search": {
        "rerank_results": true,
        "combine_strategies": ["weighted_average", "majority_vote"],
        "confidence_threshold": 0.75
    }
}
```

### Training Data Management

```python
from automation_script_agent.training import TrainingManager

# Initialize training manager
training_manager = TrainingManager(config.vector_db_config)

# Add training example
training_example = {
    "input_text": "Close the project and save changes",
    "expected_csv": '"R","project","ProjectManager","closeProject","1","save"',
    "expected_text": "1. Save current changes\n2. Close project",
    "metadata": {
        "domain": "project_management",
        "complexity": "medium",
        "user_id": "user123",
        "timestamp": "2025-09-09T10:30:00Z"
    }
}

training_manager.add_example(training_example)

# Search for similar examples
similar = training_manager.find_similar(
    "Save and close current project", 
    top_k=3,
    include_metadata=True
)

# Export training data
training_manager.export_training_data("./backup/training_export.json")

# Import training data
training_manager.import_training_data("./backup/training_export.json")
```

---

## ⚙️ Configuration

The application uses YAML configuration files located in the `config/` directory:

- `development.yaml`: Development environment settings
- `production.yaml`: Production environment settings
- `vector_db_config.json`: Vector database and training configuration
- `web_ui_config.json`: Web UI server settings and interface configuration

---

## 🔍 Java Implementation Validation

### Requirements

All automation functions referenced in generated CSV scripts must exist as actual Java implementations in the `auto_src` directory of the mainline source code repository. The validation system ensures:

1. **Package Structure**: Package paths in CSV entries must correspond to actual directory structures in `auto_src/`
2. **Class Existence**: Java class files must exist in the correct package directories
3. **Method Signatures**: Method names and parameter counts must match actual implementations
4. **Public Accessibility**: All referenced methods must be public and accessible

### Validation Process

```bash
# Validate against auto_src directory
automation-agent validate --auto-src-path ./path/to/auto_src --csv-file generated_script.csv

# Generate with validation enabled
automation-agent convert --input "Click login button" --validate-java --auto-src ./auto_src
```

### Example Validation

**Generated CSV Entry:**
```csv
"R","ui","ButtonHandler","clickElement","2","#login-btn","5"
```

**Required Java Implementation in auto_src/ui/ButtonHandler.java:**
```java
package ui;

public class ButtonHandler {
    public void clickElement(String selector, String timeout) {
        // Implementation code
    }
}
```

**Validation Checks:**
- ✓ Package `ui` exists as directory `auto_src/ui/`
- ✓ Class `ButtonHandler` exists as file `auto_src/ui/ButtonHandler.java`
- ✓ Method `clickElement` exists with 2 parameters
- ✓ Method is public and accessible

### Validation Configuration

```json
{
    "validation_rules": {
        "strict_mode": true,
        "check_package_structure": true,
        "verify_class_existence": true,
        "validate_method_signatures": true,
        "check_parameter_counts": true,
        "require_public_methods": true
    },
    "auto_src_settings": {
        "base_path": "./auto_src",
        "java_file_extension": ".java",
        "package_separator": "/"
    }
}
```

### Environment Variables

Key environment variables:

- `AUTOMATION_ENV`: Environment (development/production)
- `LOG_LEVEL`: Logging level (DEBUG/INFO/WARNING/ERROR)
- `CONFIG_PATH`: Path to configuration file
- `VECTOR_DB_PATH`: Path to vector database storage
- `AUTO_SRC_PATH`: Path to Java source code directory containing automation functions
- `WEB_UI_HOST`: Web UI host address (default: localhost)
- `WEB_UI_PORT`: Web UI port number (default: 8080)

**auto_src Path Configuration Examples:**
```bash
# Set via environment variable (Windows)
set AUTO_SRC_PATH=C:\projects\automation\auto_src
automation-agent web-ui

# Set via environment variable (Linux/macOS)  
export AUTO_SRC_PATH=/home/user/projects/automation/auto_src
automation-agent web-ui

# Override via command line (takes precedence over environment variable)
automation-agent web-ui --auto-src ./custom/auto_src --port 8080
```

---

## 🧪 Testing

### Run Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src --cov-report=html

# Run specific test file
pytest tests/unit/test_agent.py

# Run with verbose output
pytest -v
```

### Test Categories

- **Unit Tests**: Test individual components in isolation
- **Integration Tests**: Test component interactions
- **End-to-End Tests**: Test complete workflows

---

## 🔧 Development

### Code Quality

```bash
# Format code
black src tests

# Sort imports
isort src tests

# Lint code
flake8 src tests

# Type checking
mypy src

# Run all checks
pre-commit run --all-files
```

### Adding New Features

1. Create feature branch
2. Implement with tests
3. Update documentation
4. Submit pull request

---

## 🚀 Deployment

### Docker Deployment

```bash
# Build image
docker build -t automation-script-agent .

# Run container
docker run -d --name automation-agent \
  -v $(pwd)/config:/app/config \
  -v $(pwd)/logs:/app/logs \
  automation-script-agent
```

### Docker Compose

```bash
# Start services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

### Production Deployment

1. **Environment Setup**:
   ```bash
   export AUTOMATION_ENV=production
   export LOG_LEVEL=INFO
   ```

2. **Install and Configure**:
   ```bash
   pip install automation-script-agent
   # Configure production.yaml
   ```

3. **Run as Service**:
   ```bash
   automation-agent --daemon --config config/production.yaml
   ```

---

## 📊 Monitoring and Logging

- **Logs**: Structured logging to files and console
- **Metrics**: Performance and usage metrics
- **Health Checks**: Built-in health monitoring
- **Alerts**: Configurable alerting system

---

## 🔒 Security

- **Configuration**: Sensitive data in environment variables
- **Logging**: No sensitive information in logs
- **Dependencies**: Regular security updates
- **Access Control**: Role-based access control

---

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Ensure all tests pass
6. Submit a pull request

### Development Guidelines

- Follow PEP 8 style guidelines
- Write comprehensive tests
- Update documentation
- Use type hints
- Follow the Single Responsibility Principle

---

## 🛠️ Tech Stack

### Core Architecture

- **Python 3.9+** - Modern language with type safety and async support
- **Flask** - Lightweight web framework for the interactive UI
- **Pydantic** - Data validation and configuration management
- **Click** - Rich command-line interface framework

### AI/ML Components

- **ChromaDB** - Vector database for semantic search and training
- **Sentence Transformers** - Text embeddings for natural language understanding
- **NumPy & Scikit-learn** - Machine learning and numerical computing

### Frontend & UI

- **Bootstrap 5** - Responsive web interface design
- **Jinja2** - Template engine for dynamic HTML
- **Highlight.js** - Syntax highlighting for code display

### Development Tools

- **pytest** - Testing framework with coverage
- **Black, isort, Flake8** - Code formatting and linting
- **mypy** - Static type checking
- **Docker** - Containerization and deployment

<details>
<summary><strong>🔧 Development & Code Quality Dependencies</strong></summary>

- **Testing Framework**:
  - **pytest 7.0+**: Main testing framework with fixtures and parametrization
  - **pytest-cov 4.0+**: Code coverage reporting and analysis
  - **pytest-mock 3.10+**: Mocking utilities for isolated testing
- **Code Quality Tools**:
  - **Black 23.0+**: Automatic code formatting for consistent Python style
  - **isort 5.12+**: Import sorting and organization
  - **Flake8 6.0+**: Linting and static code analysis for code quality
  - **mypy 1.0+**: Static type checking for enhanced reliability
  - **pre-commit 3.0+**: Git hooks for automated code quality enforcement

</details>

<details>
<summary><strong>🚀 Infrastructure & Deployment Dependencies</strong></summary>

- **Containerization**:
  - **Docker**: Container platform for consistent deployment
  - **Docker Compose**: Multi-container orchestration for development/production
- **Package Management**:
  - **setuptools 61.0+**: Python package building and distribution
  - **pip**: Dependency management and package installation
- **Environment Management**:
  - **Python-dotenv 1.0+**: Environment variable loading and management
  - **Virtual environments**: Isolated Python environments for development

</details>

<details>
<summary><strong>🛠️ Utilities & Supporting Dependencies</strong></summary>

- **User Interface Enhancement**:
  - **Rich 13.0+**: Enhanced terminal output with colors, tables, progress bars
  - Improved CLI user experience with formatted output
- **External Communications**:
  - **Requests 2.31+**: HTTP client for external API communications
  - RESTful API consumption and web service integration
- **System Integration**:
  - **Logging**: Built-in Python logging with structured output
  - Multiple log handlers and configurable log levels
  - File and console logging with rotation support

</details>

### 📊 Tech Stack by Purpose

| **Purpose** | **Technologies Used** | **Why Chosen** |
|-------------|----------------------|----------------|
| **Agent Core** | Python 3.9+, Pydantic, Click, PyYAML | Type safety, modern Python features, rich CLI experience |
| **Web Interface** | Flask, Flask-CORS, Jinja2, Bootstrap, Highlight.js | Lightweight, responsive UI with syntax highlighting |
| **AI/ML Training** | ChromaDB, Sentence Transformers, NumPy, Scikit-learn | Semantic search, vector embeddings, local deployment |
| **Code Quality** | pytest, Black, isort, Flake8, mypy, pre-commit | Comprehensive testing, formatting, type checking |
| **Deployment** | Docker, Docker Compose, setuptools | Containerization, consistent environments |
| **User Experience** | Rich, Requests, Logging | Enhanced terminal output, HTTP communication |

### 🏗️ Architecture Decisions

- **Flask over FastAPI**: Chosen for simplicity and mature ecosystem for web UI requirements
- **ChromaDB over Pinecone**: Open-source vector database for local deployment and data privacy
- **Click over argparse**: Rich CLI experience with automatic help generation and validation
- **Pydantic for Configuration**: Type-safe configuration management with validation
- **Bootstrap for UI**: Rapid development of responsive web interface without custom CSS
- **Docker for Deployment**: Consistent deployment across development, testing, and production environments

---

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

---

## 🆘 Support

- **Documentation**: [Project Wiki](link-to-wiki)
- **Issues**: [GitHub Issues](link-to-issues)
- **Discussions**: [GitHub Discussions](link-to-discussions)

---

## 📈 Roadmap

- [ ] Enhanced automation workflows
- [ ] Web dashboard interface
- [ ] Cloud provider integrations
- [ ] Advanced scheduling capabilities
- [ ] Machine learning integration

---

**Note**: This project follows semantic versioning and maintains backward compatibility within major versions.
