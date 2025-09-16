# Callstack Performance Comparison Feature

## Overview

The **Compare Callstack Performance** feature provides comprehensive hierarchical analysis of callstack performance data between two CSV files. This feature is designed to identify performance degradations and new methods introduced between different versions or test runs.

## Key Features

- **📊 Hierarchical Analysis**: Compares callstack data level-by-level using semicolon-delimited hierarchy paths
- **🆕 New Method Detection**: Identifies methods introduced in the comparison file
- **📈 Performance Degradation Detection**: Finds methods with increased execution time
- **🎯 Precise Matching**: Uses CallstackID for accurate comparison between files
- **📋 Structured Output**: Exports results in CSV format with detailed metrics
- **🔍 Interactive UI**: User-friendly Streamlit interface with filtering and visualization

## CSV File Format Requirements

Your CSV files must contain these exact columns:

| Column Name    | Description                                                    | Example                              |
|----------------|----------------------------------------------------------------|--------------------------------------|
| CallstackID    | Unique identifier for matching callstacks between files       | `CS-1987`, `CS-2251`                |
| MethodName     | Name of the method being analyzed                             | `MemoryAllocator`, `DatabaseWriter`  |
| HierarchyPath  | Semicolon-delimited path showing method hierarchy            | `MainApp;DataProcessor;MemoryAllocator` |
| TotalTime      | Execution time (supports: `850ms`, `1.2s`, `120`)           | `850ms`, `1.2s`, `120`              |

### Example CSV Structure

```csv
CallstackID,MethodName,HierarchyPath,TotalTime
CS-1987,MainApp,MainApp,1000ms
CS-1987,DataProcessor,MainApp;DataProcessor,800ms
CS-1987,MemoryAllocator,MainApp;DataProcessor;MemoryAllocator,120ms
CS-2251,DatabaseWriter,MainApp;DataLayer;DatabaseWriter,600ms
```

## Analysis Rules (LLM-Guided)

The comparison engine follows these precise rules:

### 1. Callstack Matching
- Pairs entries using `CallstackID` across both files
- Only compares callstacks present in both files
- Ignores callstacks unique to either file

### 2. Hierarchy Analysis
For each matched callstack pair:
- Splits `HierarchyPath` into levels using semicolon delimiter
- Compares hierarchy trees level-by-level:
  - Level 1: Root methods
  - Level N: Nth-level methods in hierarchy

### 3. Issue Detection

**NEW METHOD (Case Type: "1 - New Method")**
- Method exists at same parent level in File2 but not in File1's equivalent position
- Example: `NewCacheManager` appears in File2's hierarchy but not in File1

**PERFORMANCE DEGRADATION (Case Type: "3 - Performance Degradation")**
- Same hierarchical position with File2.TotalTime > File1.TotalTime
- Example: `MemoryAllocator` takes longer in File2 than File1

### 4. Exclusion Rules
- Methods present in File1 but missing in File2 are excluded
- Methods with equal or reduced time are omitted
- Time differences calculated as `File2.Time - File1.Time`

## Output Format

Results are exported in CSV format with these columns:

| Column Name       | Description                                  | Example                    |
|-------------------|----------------------------------------------|----------------------------|
| CaseType          | "1 - New Method" or "3 - Performance Degradation" | "1 - New Method"     |
| CallstackID       | Matched callstack identifier                 | "CS-2251"                  |
| MethodName        | Target method name                           | "NewDatabaseWriter"        |
| HierarchyLevel    | Numeric position in hierarchy (1=root)       | 3                         |
| File1_TotalTime   | Time from first file (blank for new methods) | "120ms" or ""             |
| File2_TotalTime   | Time from second file                        | "850ms"                    |
| TimeDifference    | Absolute difference with +/- prefix          | "+850ms" or "+300ms"      |

### Example Output

```csv
CaseType,CallstackID,MethodName,HierarchyLevel,File1_TotalTime,File2_TotalTime,TimeDifference
1 - New Method,CS-2251,NewDatabaseWriter,3,,850ms,+850ms
3 - Performance Degradation,CS-1987,MemoryAllocator,2,120ms,420ms,+300ms
```

## Usage Instructions

### 1. Access the Feature
- Open the Streamlit application
- Select **"🔍 Compare Callstack Performance"** from the "Select Operation Mode" dropdown

### 2. Upload Files
- **File 1 (Baseline)**: Upload your baseline/reference CSV file
- **File 2 (Comparison)**: Upload the comparison CSV file

### 3. Configure Analysis
- **Show summary statistics**: Display overview metrics
- **Export format**: Choose CSV or Excel output
- **Sort results by**: Order results by Case Type, Callstack ID, etc.
- **Show detailed analysis**: Enable expandable detailed view

### 4. Run Comparison
- Click **"🔍 Run Comparison Analysis"**
- Review results in the interactive table
- Use filters to focus on specific case types or callstacks

### 5. Export Results
- Download results as CSV or Excel format
- Results include timestamp in filename for tracking

## Test Data

Sample test files are available in the `test_data/` directory:
- `callstack_baseline.csv`: Sample baseline data
- `callstack_comparison.csv`: Sample comparison data
- `comparison_results.csv`: Expected output format

You can run the test validation with:
```bash
python tests/test_callstack_comparison.py
```

## Integration Notes

- **Backward Compatibility**: Fully maintains existing functionality
- **Error Handling**: Comprehensive validation and user feedback
- **Performance**: Optimized for large CSV files with thousands of callstacks
- **Dependencies**: Uses pandas for data processing, no additional requirements

## Technical Architecture

- **Engine**: `src/comparison/callstack_comparator.py` - Core comparison logic
- **UI**: `src/comparison/callstack_comparison_ui.py` - Streamlit interface
- **Integration**: Seamlessly integrated into main application navigation
- **Testing**: Comprehensive validation with realistic test data

## Troubleshooting

### Common Issues

1. **"Missing required columns" error**
   - Ensure your CSV has exact column names: `CallstackID`, `MethodName`, `HierarchyPath`, `TotalTime`

2. **"No common CallstackIDs found" error**
   - Verify that both files have matching CallstackID values
   - Check for typos in CallstackID values

3. **Time parsing errors**
   - Supported formats: `850ms`, `1.2s`, `120` (assumed ms)
   - Ensure consistent time units across files

4. **Empty results**
   - This indicates no new methods or performance degradations were found
   - All methods have equal or improved performance

### Performance Considerations

- **Large Files**: The engine efficiently handles thousands of callstack entries
- **Memory Usage**: Data is processed in chunks to minimize memory footprint
- **Export Speed**: CSV export is optimized for quick downloads

## Example Workflow

1. **Collect Data**: Export callstack data from your profiling tools
2. **Format CSV**: Ensure proper column structure and hierarchy paths
3. **Upload Files**: Use the web interface to upload baseline and comparison files
4. **Analyze**: Run comparison and review results
5. **Export**: Download results for further analysis or reporting
6. **Action**: Use insights to optimize performance critical paths

This feature provides actionable insights for performance optimization by precisely identifying where new overhead was introduced and which existing methods experienced degradation.