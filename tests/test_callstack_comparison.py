"""
Test data for callstack comparison functionality.
Sample CSV files to validate the comparison engine.
"""

# File 1 content (baseline)
file1_content = """CallstackID,MethodName,HierarchyPath,TotalTime
CS-1987,MainApp,MainApp,1000ms
CS-1987,DataProcessor,MainApp;DataProcessor,800ms
CS-1987,MemoryAllocator,MainApp;DataProcessor;MemoryAllocator,120ms
CS-2251,MainApp,MainApp,900ms
CS-2251,DataLayer,MainApp;DataLayer,700ms
CS-2251,DatabaseWriter,MainApp;DataLayer;DatabaseWriter,600ms
CS-3045,ServiceManager,ServiceManager,500ms
CS-3045,AuthService,ServiceManager;AuthService,300ms
"""

# File 2 content (comparison)
file2_content = """CallstackID,MethodName,HierarchyPath,TotalTime
CS-1987,MainApp,MainApp,1000ms
CS-1987,DataProcessor,MainApp;DataProcessor,800ms
CS-1987,MemoryAllocator,MainApp;DataProcessor;MemoryAllocator,420ms
CS-1987,NewCacheManager,MainApp;DataProcessor;NewCacheManager,150ms
CS-2251,MainApp,MainApp,900ms
CS-2251,DataLayer,MainApp;DataLayer,700ms
CS-2251,DatabaseWriter,MainApp;DataLayer;DatabaseWriter,850ms
CS-2251,NewConnectionPool,MainApp;DataLayer;NewConnectionPool,200ms
CS-3045,ServiceManager,ServiceManager,500ms
CS-3045,AuthService,ServiceManager;AuthService,300ms
CS-3045,TokenValidator,ServiceManager;AuthService;TokenValidator,100ms
"""

if __name__ == "__main__":
    import tempfile
    import os
    from pathlib import Path

    # Get the parent directory (where src is located)
    parent_dir = Path(__file__).parent.parent

    # Create test data directory
    test_data_dir = parent_dir / "test_data"
    test_data_dir.mkdir(exist_ok=True)

    # Write test files
    file1_path = test_data_dir / "callstack_baseline.csv"
    file2_path = test_data_dir / "callstack_comparison.csv"

    with open(file1_path, "w") as f:
        f.write(file1_content)

    with open(file2_path, "w") as f:
        f.write(file2_content)

    print(f"✅ Test data files created:")
    print(f"   📄 {file1_path}")
    print(f"   📄 {file2_path}")

    # Test the comparison engine
    try:
        import sys

        sys.path.append(str(parent_dir / "src"))

        # Import with proper error handling for linting
        try:
            from comparison.callstack_comparator import CallstackComparator  # type: ignore
        except ImportError:
            # Fallback import for different path configurations
            import sys
            import os

            src_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "src")
            sys.path.insert(0, src_path)
            from comparison.callstack_comparator import CallstackComparator  # type: ignore

        comparator = CallstackComparator()
        results = comparator.compare_files(str(file1_path), str(file2_path))

        print(f"\n🔍 Comparison Results:")
        print(f"   📊 Total issues found: {len(results)}")

        for result in results:
            print(
                f"   {result['CaseType']}: {result['MethodName']} (Level {result['HierarchyLevel']})"
            )
            print(f"      Callstack: {result['CallstackID']}")
            print(f"      Time Change: {result['TimeDifference']}")
            print()

        # Test CSV export
        csv_output = comparator.export_results_to_csv()
        export_path = test_data_dir / "comparison_results.csv"

        with open(export_path, "w") as f:
            f.write(csv_output)

        print(f"📄 Results exported to: {export_path}")

        # Get summary stats
        stats = comparator.get_summary_stats()
        print(f"\n📈 Summary Statistics:")
        print(f"   🆕 New Methods: {stats['new_methods']}")
        print(f"   📈 Performance Degradations: {stats['performance_degradations']}")
        print(f"   🧵 Callstacks Analyzed: {stats['callstacks_analyzed']}")

        print("\n✅ Callstack comparison feature validation completed successfully!")

    except Exception as e:
        print(f"❌ Test failed: {str(e)}")
        import traceback

        traceback.print_exc()
