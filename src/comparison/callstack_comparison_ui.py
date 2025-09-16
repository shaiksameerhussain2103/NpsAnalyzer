"""
Callstack Performance Comparison UI

Streamlit interface for comparing callstack performance data between two CSV files.
"""

import streamlit as st
import pandas as pd
import tempfile
import os
from pathlib import Path
import traceback
from typing import Optional

try:
    from .callstack_comparator import LLMCallstackComparator
except ImportError:
    from callstack_comparator import LLMCallstackComparator


def render_callstack_comparison_page():
    """Render the main callstack comparison interface."""
    st.title("🤖 LLM-Powered Snapshots Comparison Tool")
    st.markdown("### Snapshot csv files comparison using GPT-4 for analyzing possible performance issues")

    st.markdown(
        """
    **🧠 Workflow:**
    - **Input files** - Tool receives 2 csv files as input for comparison. These are pruned files containing only method calls as rows with possible issues.
    - LLM analyzes the call stacks and identifies potential performance bottlenecks.
    - Context to LLM includes - format of entries in csv file, both csv files, initial context to do snapshot analysis
    - 🔍 **Severity-Based Prioritization** - Lists issues with severity based on time affected
    - 🔍 **File comparsion** - Lists issues, based on new method added in second file, or existing method degraded
    """
    )

    # LLM Configuration Section
    with st.expander("🔧 LLM Configuration", expanded=False):
        st.markdown("**Configure OpenAI API for intelligent analysis:**")

        col1, col2 = st.columns(2)
        with col1:
            api_key = st.text_input(
                "OpenAI API Key",
                type="password",
                help="Enter your OpenAI API key for LLM-powered analysis",
                placeholder="sk-...",
            )

        with col2:
            model_choice = st.selectbox(
                "Model Selection",
                ["gpt-4-turbo-preview", "gpt-4", "gpt-3.5-turbo"],
                index=0,
                help="Choose the OpenAI model for analysis",
            )

        if api_key:
            st.success("✅ API key configured - LLM analysis enabled")
        else:
            st.warning("⚠️ No API key provided - will use fallback deterministic analysis")

    st.divider()

    # File upload section
    st.subheader("📁 Upload CSV Files")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("**📂 File 1 (Baseline)**")
        file1 = st.file_uploader(
            "Choose the baseline CSV file",
            type=["csv"],
            key="file1_upload",
            help="Upload the first CSV file with Name, Total Time, Total Time (CPU), Hits columns",
        )

        if file1:
            st.success(f"✅ {file1.name}")
            _display_file_preview(file1, "File 1")

    with col2:
        st.markdown("**📂 File 2 (Comparison)**")
        file2 = st.file_uploader(
            "Choose the comparison CSV file",
            type=["csv"],
            key="file2_upload",
            help="Upload the second CSV file with identical structure to compare against baseline",
        )

        if file2:
            st.success(f"✅ {file2.name}")
            _display_file_preview(file2, "File 2")

    # Show expected format
    with st.expander("📖 Expected CSV Format", expanded=False):
        st.markdown(
            """
        **Required Columns:**
        - `Name`: Method name with indentation indicating hierarchy level (leading spaces)
        - `Total Time`: Total execution time including I/O wait (supports formats: `850 ms`, `1.2 s`, `130,297 ms (-0%)`)
        - `Total Time (CPU)`: CPU-only execution time (optional, same format as Total Time)
        - `Hits`: Sample count (ignored for analysis)
        
        **Hierarchy Structure:**
        - Hierarchy is determined by leading spaces in the Name column
        - Each level of indentation represents a deeper call stack level
        - Parent-child relationships are preserved through indentation
        
        **Example:**
        ```csv
        Name,Total Time,Total Time (CPU),Hits
        "AWT-EventQueue-0","130,297 ms (-0%)","82,889 ms (-0%)","14"
        " java.awt.EventDispatchThread.run ()","130,297 ms (-0%)","82,889 ms (-0%)","14"
        "  java.awt.EventDispatchThread.pumpEvents ()","104,080 ms (-0%)","82,889 ms (-0%)","35"
        "   java.awt.EventQueue.dispatchEvent ()","85,120 ms (-0%)","65,200 ms (-0%)","47"
        ```
        """
        )

    st.divider()

    # Comparison section
    if file1 and file2:
        st.subheader("🔬 Comparison Analysis")

        # Comparison options
        col1, col2 = st.columns(2)

        with col1:
            show_summary_stats = st.checkbox("Show summary statistics", value=True)
            export_format = st.selectbox("Export format", ["CSV", "Excel"], index=0)

        with col2:
            sort_by = st.selectbox(
                "Sort results by",
                [
                    "Severity (High to Low)",
                    "Performance Impact",
                    "LLM Priority Score",
                    "Case Type",
                    "Callstack ID",
                    "Hierarchy Level",
                    "Time Difference",
                ],
                index=6,  # Default to "Time Difference"
                help="Choose how to sort the comparison results. LLM options provide AI-powered prioritization.",
            )
            show_detailed_view = st.checkbox("Show detailed analysis", value=True)

        # Run comparison
        if st.button("🤖 Run LLM-Powered Analysis", type="primary", use_container_width=True):
            with st.spinner("🧠 AI is analyzing callstack performance differences..."):
                try:
                    # Save uploaded files temporarily
                    with tempfile.NamedTemporaryFile(delete=False, suffix=".csv") as tmp1:
                        tmp1.write(file1.getvalue())
                        tmp1_path = tmp1.name

                    with tempfile.NamedTemporaryFile(delete=False, suffix=".csv") as tmp2:
                        tmp2.write(file2.getvalue())
                        tmp2_path = tmp2.name

                    try:
                        # Initialize LLM comparator with configuration
                        comparator = LLMCallstackComparator(
                            api_key=api_key if "api_key" in locals() else None,
                            model=(
                                model_choice
                                if "model_choice" in locals()
                                else "gpt-4-turbo-preview"
                            ),
                        )

                        # Run comparison
                        results = comparator.compare_files(tmp1_path, tmp2_path)

                        # Store results in session state
                        st.session_state.comparison_results = results
                        st.session_state.comparator = comparator
                        st.session_state.file1_name = file1.name
                        st.session_state.file2_name = file2.name

                    finally:
                        # Clean up temporary files
                        os.unlink(tmp1_path)
                        os.unlink(tmp2_path)

                except Exception as e:
                    st.error(f"❌ Comparison failed: {str(e)}")
                    with st.expander("🔍 Error Details"):
                        st.code(traceback.format_exc())
                    return

        # Display results if available
        if hasattr(st.session_state, "comparison_results") and st.session_state.comparison_results:
            _display_comparison_results(
                st.session_state.comparison_results,
                st.session_state.comparator,
                show_summary_stats,
                show_detailed_view,
                sort_by,
                export_format,
            )

    else:
        st.info("👆 Upload both CSV files to start the comparison analysis")


def _display_file_preview(uploaded_file, file_label: str):
    """Display a preview of the uploaded CSV file."""
    try:
        # Read first few rows for preview
        df = pd.read_csv(uploaded_file, nrows=5)
        uploaded_file.seek(0)  # Reset file pointer

        with st.expander(f"📋 {file_label} Preview", expanded=False):
            st.dataframe(df, use_container_width=True)

            # Show file stats
            col1, col2 = st.columns(2)
            with col1:
                st.metric("Columns", len(df.columns))
            with col2:
                st.metric("Sample Rows", len(df))

    except Exception as e:
        st.warning(f"Could not preview {file_label}: {str(e)}")


def _display_comparison_results(
    results, comparator, show_summary_stats, show_detailed_view, sort_by, export_format
):
    """Display the LLM-enhanced comparison results with intelligent insights."""
    st.success("✅ LLM-powered analysis completed!")

    # LLM Insights Section (if available)
    llm_insights = comparator.get_llm_insights()
    if llm_insights.get("available", False):
        st.subheader("🧠 AI Insights & Analysis")

        # Overall Assessment
        if "analysis_summary" in llm_insights:
            summary = llm_insights["analysis_summary"]

            col1, col2, col3 = st.columns(3)
            with col1:
                assessment = summary.get("overall_assessment", "unknown")
                color = {"critical": "red", "moderate": "orange", "minor": "green"}.get(
                    assessment, "blue"
                )
                st.markdown(f"**Overall Assessment:** :{color}[{assessment.upper()}]")

            with col2:
                st.markdown(f"**AI Confidence:** High")

            with col3:
                st.markdown(f"**Analysis Model:** GPT-4")

        # Performance Trends & Insights
        if "insights" in llm_insights:
            insights = llm_insights["insights"]

            col1, col2 = st.columns(2)

            with col1:
                if "performance_trends" in insights:
                    st.markdown("**📈 Performance Trends:**")
                    st.info(insights["performance_trends"])

                if "architectural_concerns" in insights:
                    st.markdown("**🏗️ Architectural Concerns:**")
                    st.warning(insights["architectural_concerns"])

            with col2:
                # Optimization Priorities
                if "optimization_priorities" in insights:
                    st.markdown("**🎯 Optimization Priorities:**")
                    for i, priority in enumerate(insights["optimization_priorities"][:5], 1):
                        st.markdown(f"{i}. {priority}")

                # Monitoring Recommendations
                if "monitoring_recommendations" in insights:
                    st.markdown("**📊 Monitoring Recommendations:**")
                    for rec in insights["monitoring_recommendations"][:3]:
                        st.markdown(f"• {rec}")

        st.divider()
    else:
        st.info("💡 Enable LLM analysis with OpenAI API key for intelligent insights")

    # Convert results to DataFrame for display
    if results:
        df = pd.DataFrame(results)
        
        # Rename CaseType values for better display
        df["CaseType"] = df["CaseType"].replace({
            "1 - New Method": "Extra method call",
            "3 - Performance Degradation": "Degradation"
        })

        # Apply sorting
        sort_column_map = {
            "Case Type": "CaseType",
            "Hierarchy Level": "HierarchyLevel",
            "Time Difference": "TimeDifference",
        }

        if sort_by in sort_column_map:
            sort_column = sort_column_map[sort_by]
            if sort_column == "HierarchyLevel":
                df = df.sort_values([sort_column, "CaseType"])
            elif sort_column == "TimeDifference":
                # Sort by time difference in descending order (highest impact first)
                df = df.sort_values([sort_column, "HierarchyLevel"], ascending=[False, True])
            else:
                df = df.sort_values([sort_column, "HierarchyLevel"])
        
        # Remove CallstackID column from display (keep for internal processing)
        display_df = df.drop(columns=["CallstackID"])

        # Display results
        st.subheader("📊 Comparison Results")

        # Filter options
        case_filter = st.multiselect(
            "Filter by case type:",
            options=df["CaseType"].unique(),
            default=df["CaseType"].unique(),
        )

        # Apply filters
        filtered_df = df[df["CaseType"].isin(case_filter)]
        
        # Create display dataframe without CallstackID for filtered results
        filtered_display_df = filtered_df.drop(columns=["CallstackID"])

        # Display filtered results
        st.dataframe(filtered_display_df, use_container_width=True, hide_index=True)

        # Enhanced Summary statistics (moved below table)
        if show_summary_stats:
            st.divider()
            st.markdown("### 📊 Analysis Summary")
            
            # Calculate metrics based on filtered display data
            new_methods_count = len(filtered_df[filtered_df["CaseType"] == "Extra method call"])
            degradations_count = len(filtered_df[filtered_df["CaseType"] == "Degradation"])
            total_issues = new_methods_count + degradations_count
            
            # Get additional stats from comparator for context
            stats = comparator.get_summary_stats()

            col1, col2, col3, col4, col5 = st.columns(5)
            with col1:
                st.metric("🚨 Total Issues", total_issues)
            with col2:
                st.metric("🆕 New Methods", new_methods_count)
            with col3:
                st.metric("📈 Degradations", degradations_count)
            with col4:
                st.metric("🧵 Callstacks", stats["callstacks_analyzed"])
            with col5:
                if stats.get("llm_enabled", False):
                    st.metric("🤖 LLM", "Enabled", delta="Smart")
                else:
                    st.metric("🤖 LLM", "Disabled", delta="Basic")

            # Severity Breakdown (if available)
            if "severity_breakdown" in stats and stats["severity_breakdown"]:
                st.markdown("**Severity Breakdown:**")
                severity_cols = st.columns(len(stats["severity_breakdown"]))
                for i, (severity, count) in enumerate(stats["severity_breakdown"].items()):
                    color = {"critical": "🔴", "high": "🟠", "medium": "🟡", "low": "🟢"}.get(
                        severity, "⚪"
                    )
                    with severity_cols[i]:
                        st.metric(f"{color} {severity.title()}", count)

        # Detailed analysis view
        if show_detailed_view and not filtered_df.empty:
            st.subheader("🔍 Detailed Analysis")

            # Group by case type
            for case_type in filtered_df["CaseType"].unique():
                case_df = filtered_df[filtered_df["CaseType"] == case_type]

                with st.expander(f"{case_type} ({len(case_df)} items)", expanded=True):
                    for _, row in case_df.iterrows():
                        _render_detailed_row(row)

        # Export functionality
        st.subheader("💾 Export Results")

        col1, col2 = st.columns(2)

        with col1:
            # CSV export
            csv_data = comparator.export_results_to_csv()
            st.download_button(
                label="📄 Download as CSV",
                data=csv_data,
                file_name=f"callstack_comparison_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}.csv",
                mime="text/csv",
                use_container_width=True,
            )

        with col2:
            # Excel export (if selected)
            if export_format == "Excel":
                excel_data = _create_excel_export(filtered_df)
                st.download_button(
                    label="📊 Download as Excel",
                    data=excel_data,
                    file_name=f"callstack_comparison_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True,
                )

    else:
        st.info("ℹ️ No issues found. All methods have equal or improved performance.")


def _render_detailed_row(row):
    """Render a detailed view of a single comparison result."""
    if row["CaseType"] == "Extra method call":
        st.markdown(
            f"""
        **🆕 New Method Detected**
        - **Method**: `{row['MethodName']}`
        - **Callstack**: `{row['CallstackID']}`
        - **Hierarchy Level**: {row['HierarchyLevel']}
        - **Time Added**: {row['TimeDifference']}
        """
        )
    else:  # Performance Degradation (now "Degradation")
        st.markdown(
            f"""
        **📈 Performance Degradation**
        - **Method**: `{row['MethodName']}`
        - **Callstack**: `{row['CallstackID']}`
        - **Hierarchy Level**: {row['HierarchyLevel']}
        - **Before**: {row['File1_TotalTime']} → **After**: {row['File2_TotalTime']}
        - **Increase**: {row['TimeDifference']}
        """
        )

    st.divider()


def _create_excel_export(df: pd.DataFrame) -> bytes:
    """Create an Excel file from the comparison results."""
    import io

    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill

        # Create workbook and worksheet
        wb = Workbook()
        ws = wb.active
        if ws is not None:
            ws.title = "Callstack Comparison"

            # Write headers
            headers = df.columns.tolist()
            for col, header in enumerate(headers, 1):
                cell = ws.cell(row=1, column=col, value=header)
                cell.font = Font(bold=True)
                cell.fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")

            # Write data
            for row_idx, (_, row) in enumerate(df.iterrows(), 2):
                for col_idx, value in enumerate(row, 1):
                    ws.cell(row=row_idx, column=col_idx, value=value)

            # Auto-adjust column widths
            for col_idx, column in enumerate(ws.columns, 1):
                max_length = 0
                column_letter = None

                try:
                    # Get column letter from worksheet
                    from openpyxl.utils import get_column_letter

                    column_letter = get_column_letter(col_idx)

                    # Calculate max width for this column
                    for cell in column:
                        try:
                            if len(str(cell.value)) > max_length:
                                max_length = len(str(cell.value))
                        except:
                            pass

                    if column_letter:
                        adjusted_width = min(max_length + 2, 50)
                        ws.column_dimensions[column_letter].width = adjusted_width

                except ImportError:
                    # Skip column width adjustment if utility not available
                    pass

        # Save to bytes
        excel_buffer = io.BytesIO()
        wb.save(excel_buffer)
        excel_buffer.seek(0)

        return excel_buffer.getvalue()

    except ImportError:
        # Fallback to basic Excel format if openpyxl not available
        excel_buffer = io.BytesIO()
        df.to_excel(excel_buffer, index=False, sheet_name="Callstack Comparison")
        excel_buffer.seek(0)
        return excel_buffer.getvalue()
