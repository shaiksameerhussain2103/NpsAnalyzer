"""
LLM-Powered Callstack Performance Comparison Engine

This module provides intelligent callstack performance analysis using OpenAI's GPT-4
for advanced pattern recognition, root cause analysis, and optimization recommendations.
"""

import pandas as pd
import json
import os
import io
import time
from typing import Dict, List, Tuple, Any, Optional
import re
import asyncio
from datetime import datetime

try:
    import openai
    from openai import OpenAI

    OPENAI_AVAILABLE = True
except ImportError:
    openai = None
    OpenAI = None
    OPENAI_AVAILABLE = False


class LLMCallstackComparator:
    """LLM-powered engine for intelligent callstack performance analysis."""

    def __init__(self, api_key: Optional[str] = None, model: str = "gpt-4-turbo-preview"):
        """
        Initialize the LLM-powered callstack comparator.

        Args:
            api_key: OpenAI API key. If None, will try to get from environment
            model: OpenAI model to use for analysis
        """
        self.file1_data: Optional[pd.DataFrame] = None
        self.file2_data: Optional[pd.DataFrame] = None
        self.comparison_results: List[Dict[str, Any]] = []
        self.llm_insights: str = ""
        self.model: str = model

        # Initialize multiple AI clients for parallel processing
        self.llm_enabled: bool = False
        self.api_keys = [
            api_key or os.getenv("OPENAI_API_KEY"),
            os.getenv("OPENAI_API_KEY2"), 
            os.getenv("OPENAI_API_KEY3")
        ]
        
        # Filter out None values and create clients
        self.api_keys = [key for key in self.api_keys if key is not None]
        self.ai_clients = []
        
        if OPENAI_AVAILABLE and OpenAI is not None and self.api_keys:
            try:
                for i, api_key in enumerate(self.api_keys):
                    client = OpenAI(
                        api_key=api_key,
                        base_url="https://api.siemens.com/llm/v1",
                    )
                    self.ai_clients.append(client)
                
                # For backward compatibility, keep the original client reference
                self.client = self.ai_clients[0] if self.ai_clients else None
                self.llm_enabled = True
                
                # Rate limiting: Each key allows 60 requests/minute
                self.requests_per_minute_per_key = 60
                self.total_requests_per_minute = len(self.ai_clients) * self.requests_per_minute_per_key
                
                # Track usage per key to implement fair distribution
                self.key_usage_tracker = {i: {'requests': 0, 'last_reset': time.time()} for i in range(len(self.ai_clients))}
                
                print(f"LLM Callstack Comparator initialized with {len(self.ai_clients)} API keys")
                print(f"Total capacity: {self.total_requests_per_minute} requests/minute")
                
            except Exception as e:
                print(f"Warning: OpenAI initialization failed: {e}")
                self.ai_clients = []
                self.client = None
        else:
            print("Warning: No OpenAI API key provided. Using fallback analysis.")

        if not self.llm_enabled:
            print(
                "Warning: LLM analysis disabled. Install openai package and provide API key for intelligent analysis."
            )

    def _get_available_client(self) -> Tuple[int, Any]:
        """
        Get an available API client using round-robin with rate limit checking.
        
        Returns:
            Tuple of (client_index, client) for the least used client
        """
        current_time = time.time()
        
        # Reset counters every minute
        for key_idx in self.key_usage_tracker:
            tracker = self.key_usage_tracker[key_idx]
            if current_time - tracker['last_reset'] >= 60:
                tracker['requests'] = 0
                tracker['last_reset'] = current_time
        
        # Find the client with least usage that hasn't hit rate limit
        available_clients = []
        for i, client in enumerate(self.ai_clients):
            requests_made = self.key_usage_tracker[i]['requests']
            if requests_made < self.requests_per_minute_per_key:
                available_clients.append((i, client, requests_made))
        
        if not available_clients:
            # All clients at rate limit, use the one with oldest reset time
            oldest_reset_idx = min(self.key_usage_tracker.keys(), 
                                 key=lambda k: self.key_usage_tracker[k]['last_reset'])
            print(f"Warning: All API keys at rate limit. Using key {oldest_reset_idx + 1}")
            return oldest_reset_idx, self.ai_clients[oldest_reset_idx]
        
        # Return the client with least usage
        client_idx, client, usage = min(available_clients, key=lambda x: x[2])
        self.key_usage_tracker[client_idx]['requests'] += 1
        
        print(f"Using API key {client_idx + 1} (usage: {usage + 1}/{self.requests_per_minute_per_key})")
        return client_idx, client

    def _make_api_request_with_retry(self, messages: List[Dict], max_retries: int = 3, 
                                   retry_different_key: bool = True) -> str:
        """
        Make API request with automatic retry and key rotation on failure.
        
        Args:
            messages: List of messages for the API call
            max_retries: Maximum retry attempts
            retry_different_key: Whether to try different keys on failure
            
        Returns:
            API response content
        """
        last_error = None
        used_keys = set()
        client_idx = 0  # Initialize to avoid unbound variable warning
        
        for attempt in range(max_retries + 1):
            try:
                # Get an available client
                client_idx, client = self._get_available_client()
                
                # If retrying with different key, avoid already used keys
                if retry_different_key and attempt > 0 and client_idx in used_keys:
                    # Try to find an unused key
                    for i, alt_client in enumerate(self.ai_clients):
                        if i not in used_keys:
                            client_idx, client = i, alt_client
                            self.key_usage_tracker[client_idx]['requests'] += 1
                            break
                
                used_keys.add(client_idx)
                
                # Make the API request
                response = client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    max_tokens=4000,
                    temperature=0.1,
                )
                
                print(f"API request successful using key {client_idx + 1}")
                return response.choices[0].message.content or ""
                
            except Exception as e:
                last_error = e
                if attempt < max_retries:
                    wait_time = min(10 * (attempt + 1), 30)  # Exponential backoff
                    print(f"API request attempt {attempt + 1} failed with key {client_idx + 1}: {e}")
                    print(f"Retrying in {wait_time}s...")
                    time.sleep(wait_time)
                else:
                    print(f"All retry attempts failed. Last error: {e}")
        
        raise Exception(f"API request failed after {max_retries + 1} attempts: {last_error}")

    def parse_csv_file(self, file_path: str) -> pd.DataFrame:
        """
        Parse and validate CSV file with callstack data.

        Args:
            file_path: Path to the CSV file

        Returns:
            Parsed DataFrame with validated structure

        Raises:
            ValueError: If file structure is invalid
        """
        try:
            df = pd.read_csv(file_path)

            # Validate required columns for new format
            required_columns = ["Name", "Total Time"]
            missing_columns = [col for col in required_columns if col not in df.columns]

            if missing_columns:
                raise ValueError(f"Missing required columns: {', '.join(missing_columns)}")

            # Clean and validate data
            df = df.dropna(subset=required_columns)
            
            # Extract hierarchy level from indentation in Name column
            df["HierarchyLevel"] = df["Name"].apply(self._extract_hierarchy_level)
            df["MethodName"] = df["Name"].apply(self._extract_method_name)
            
            # Parse TotalTime - handle various formats
            df["TotalTime_Parsed"] = df["Total Time"].apply(self._parse_time_value)
            df["TotalTime_Raw"] = df["Total Time"].astype(str)
            
            # Parse CPU Time if available (optional column)
            if "Total Time (CPU)" in df.columns:
                df["CPUTime_Parsed"] = df["Total Time (CPU)"].apply(self._parse_time_value)
                df["CPUTime_Raw"] = df["Total Time (CPU)"].astype(str)
            else:
                df["CPUTime_Parsed"] = 0.0
                df["CPUTime_Raw"] = "N/A"
            
            # Generate synthetic CallstackID based on method name and hierarchy
            df["CallstackID"] = df.apply(self._generate_callstack_id, axis=1)
            
            # Create hierarchy path from indentation levels
            df["HierarchyPath"] = df.apply(self._build_hierarchy_path, axis=1)

            return df

        except Exception as e:
            raise ValueError(f"Error parsing CSV file: {str(e)}")

    def _parse_time_value(self, time_str: str) -> float:
        """Parse time value from string format to numeric milliseconds."""
        if pd.isna(time_str):
            return 0.0

        time_str = str(time_str).strip().lower()
        
        # Remove commas and percentage info from time strings like "130,297 ms (-0%)"
        time_str = re.sub(r'\s*\([^)]*\)', '', time_str)  # Remove (percentage) part
        time_str = time_str.replace(',', '')  # Remove commas

        if "ms" in time_str:
            numeric_part = re.sub(r"[^\d.]", "", time_str)
            return float(numeric_part) if numeric_part else 0.0
        elif "s" in time_str and "ms" not in time_str:
            numeric_part = re.sub(r"[^\d.]", "", time_str)
            return float(numeric_part) * 1000 if numeric_part else 0.0
        else:
            numeric_part = re.sub(r"[^\d.]", "", time_str)
            return float(numeric_part) if numeric_part else 0.0

    def _extract_hierarchy_level(self, name_str: str) -> int:
        """Extract hierarchy level based on leading spaces in method name."""
        if pd.isna(name_str):
            return 0
        
        # Count leading spaces to determine hierarchy level
        leading_spaces = len(name_str) - len(name_str.lstrip(' '))
        return leading_spaces

    def _extract_method_name(self, name_str: str) -> str:
        """Extract clean method name by removing indentation."""
        if pd.isna(name_str):
            return ""
        
        return name_str.strip()

    def _generate_callstack_id(self, row) -> str:
        """Generate a synthetic callstack ID based on method name and hierarchy."""
        method_name = row['MethodName']
        hierarchy_level = row['HierarchyLevel']
        
        # Create a simple hash-based ID
        import hashlib
        content = f"{method_name}_{hierarchy_level}"
        hash_obj = hashlib.md5(content.encode())
        return f"CS-{hash_obj.hexdigest()[:8]}"

    def _build_hierarchy_path(self, row) -> str:
        """Build hierarchy path from the current method and its level."""
        # For now, just use the method name as the path
        # In a more sophisticated version, we could track parent methods
        return row['MethodName']

    async def compare_files_with_llm(
        self, file1_path: str, file2_path: str
    ) -> List[Dict[str, Any]]:
        """
        Use LLM to perform intelligent callstack comparison analysis.

        Args:
            file1_path: Path to the first CSV file (baseline)
            file2_path: Path to the second CSV file (comparison)

        Returns:
            List of intelligent comparison results with LLM insights
        """
        try:
            # Parse both files
            self.file1_data = self.parse_csv_file(file1_path)
            self.file2_data = self.parse_csv_file(file2_path)

            # Reset results
            self.comparison_results = []

            if not self.llm_enabled:
                # Fallback to basic analysis if LLM not available
                return self._fallback_comparison()

            # Prepare data for LLM analysis
            analysis_context = self._prepare_llm_context()

            # Get LLM analysis
            llm_response = await self._get_llm_analysis(analysis_context)

            # Parse LLM response into structured results
            self.comparison_results = self._parse_llm_response(llm_response)

            return self.comparison_results

        except Exception as e:
            raise ValueError(f"Error in LLM comparison: {str(e)}")

    def compare_files(self, file1_path: str, file2_path: str) -> List[Dict[str, Any]]:
        """
        Synchronous wrapper for LLM comparison.

        Args:
            file1_path: Path to the first CSV file (baseline)
            file2_path: Path to the second CSV file (comparison)

        Returns:
            List of comparison results
        """
        try:
            # Run async LLM analysis
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                return loop.run_until_complete(self.compare_files_with_llm(file1_path, file2_path))
            finally:
                loop.close()
        except Exception as e:
            print(f"LLM analysis failed: {e}")
            # Fallback to basic analysis
            self.file1_data = self.parse_csv_file(file1_path)
            self.file2_data = self.parse_csv_file(file2_path)
            return self._fallback_comparison()

    def _prepare_llm_context(self) -> Dict[str, Any]:
        """Prepare comprehensive context for LLM analysis."""
        if self.file1_data is None or self.file2_data is None:
            raise ValueError("Data files must be loaded before preparing LLM context")

        # Create method signature for comparison (method name + hierarchy level)
        self.file1_data['MethodSignature'] = self.file1_data['MethodName'] + '_L' + self.file1_data['HierarchyLevel'].astype(str)
        self.file2_data['MethodSignature'] = self.file2_data['MethodName'] + '_L' + self.file2_data['HierarchyLevel'].astype(str)

        # Get common method signatures
        file1_methods = set(self.file1_data["MethodSignature"].unique())
        file2_methods = set(self.file2_data["MethodSignature"].unique())
        common_methods = file1_methods.intersection(file2_methods)

        # Prepare structured data for each common method
        method_data = {}

        for method_sig in common_methods:
            file1_entry = self.file1_data[self.file1_data["MethodSignature"] == method_sig].iloc[0]
            file2_entry = self.file2_data[self.file2_data["MethodSignature"] == method_sig].iloc[0]

            method_data[method_sig] = {
                "file1": {
                    "method_name": str(file1_entry["MethodName"]),
                    "total_time": str(file1_entry["TotalTime_Raw"]),
                    "total_time_parsed": float(file1_entry["TotalTime_Parsed"]),
                    "cpu_time": str(file1_entry.get("CPUTime_Raw", "N/A")),
                    "cpu_time_parsed": float(file1_entry.get("CPUTime_Parsed", 0.0)),
                    "hierarchy_level": int(file1_entry["HierarchyLevel"])
                },
                "file2": {
                    "method_name": str(file2_entry["MethodName"]),
                    "total_time": str(file2_entry["TotalTime_Raw"]),
                    "total_time_parsed": float(file2_entry["TotalTime_Parsed"]),
                    "cpu_time": str(file2_entry.get("CPUTime_Raw", "N/A")),
                    "cpu_time_parsed": float(file2_entry.get("CPUTime_Parsed", 0.0)),
                    "hierarchy_level": int(file2_entry["HierarchyLevel"])
                }
            }

        # Identify new methods (present in file2 but not file1)
        new_methods = file2_methods - file1_methods
        new_method_data = {}
        
        for method_sig in new_methods:
            file2_entry = self.file2_data[self.file2_data["MethodSignature"] == method_sig].iloc[0]
            new_method_data[method_sig] = {
                "method_name": str(file2_entry["MethodName"]),
                "total_time": str(file2_entry["TotalTime_Raw"]),
                "total_time_parsed": float(file2_entry["TotalTime_Parsed"]),
                "cpu_time": str(file2_entry.get("CPUTime_Raw", "N/A")),
                "cpu_time_parsed": float(file2_entry.get("CPUTime_Parsed", 0.0)),
                "hierarchy_level": int(file2_entry["HierarchyLevel"])
            }

        # Create summary statistics
        context = {
            "timestamp": datetime.now().isoformat(),
            "file1_stats": {
                "total_methods": int(len(self.file1_data)),
                "avg_total_time": float(self.file1_data["TotalTime_Parsed"].mean()),
                "max_total_time": float(self.file1_data["TotalTime_Parsed"].max()),
                "avg_cpu_time": float(self.file1_data.get("CPUTime_Parsed", pd.Series([0])).mean()),
                "hierarchy_levels": [int(x) for x in sorted(self.file1_data["HierarchyLevel"].unique().tolist())]
            },
            "file2_stats": {
                "total_methods": int(len(self.file2_data)),
                "avg_total_time": float(self.file2_data["TotalTime_Parsed"].mean()),
                "max_total_time": float(self.file2_data["TotalTime_Parsed"].max()),
                "avg_cpu_time": float(self.file2_data.get("CPUTime_Parsed", pd.Series([0])).mean()),
                "hierarchy_levels": [int(x) for x in sorted(self.file2_data["HierarchyLevel"].unique().tolist())]
            },
            "common_methods": int(len(common_methods)),
            "new_methods_count": int(len(new_methods)),
            "method_comparison_data": method_data,
            "new_methods_data": new_method_data
        }

        return context

    async def _get_llm_analysis(self, context: Dict[str, Any]) -> str:
        """Get intelligent analysis from LLM."""
        prompt = f"""
You are an expert performance analyst specializing in callstack analysis. Analyze the following performance data comparison between two profiling runs and provide intelligent insights.

DATA STRUCTURE:
- The CSV files contain method performance data with columns: Name, Total Time, Total Time (CPU), Hits
- Method hierarchy is indicated by indentation in the Name column (leading spaces)
- Total Time includes both wall clock and potentially I/O wait time
- Total Time (CPU) represents actual CPU usage
- Sample Count (Hits) is ignored for this analysis

ANALYSIS CONTEXT:
{json.dumps(context, indent=2)}

ANALYSIS REQUIREMENTS:
1. **New Method Detection**: Identify methods that appear in the second profiling run but not the first
2. **Performance Degradation**: Find methods with increased execution time in run 2 vs run 1
3. **CPU vs Total Time Analysis**: Compare CPU time vs total time to identify I/O vs compute bottlenecks
4. **Root Cause Analysis**: Explain WHY performance changed based on method patterns
5. **Hierarchy Impact**: Consider how changes in parent methods affect child method performance
6. **Intelligent Prioritization**: Rank issues by business impact and optimization potential

OUTPUT FORMAT (STRICT JSON):
{{
  "analysis_summary": {{
    "total_issues": <number>,
    "new_methods": <number>,
    "performance_degradations": <number>,
    "overall_assessment": "<critical/moderate/minor>"
  }},
  "detailed_findings": [
    {{
      "case_type": "1 - New Method" | "3 - Performance Degradation",
      "method_signature": "<method_name_hierarchyLevel>",
      "method_name": "<clean method name>",
      "hierarchy_level": <number>,
      "file1_total_time": "<string or empty>",
      "file1_cpu_time": "<string or empty>", 
      "file2_total_time": "<string>",
      "file2_cpu_time": "<string>",
      "total_time_difference": "<string with +/- prefix>",
      "cpu_time_difference": "<string with +/- prefix>",
      "severity": "critical|high|medium|low",
      "io_vs_cpu_analysis": "<analysis of whether this is CPU or I/O bound>",
      "root_cause": "<intelligent analysis of why this happened>",
      "business_impact": "<impact on user experience/system performance>",
      "optimization_recommendation": "<specific actionable advice>"
    }}
  ],
  "insights": {{
    "performance_trends": "<overall performance trend analysis>",
    "cpu_vs_io_patterns": "<analysis of CPU vs I/O bottlenecks>",
    "architectural_concerns": "<system design issues identified>",
    "optimization_priorities": ["<ranked list of optimization priorities>"],
    "monitoring_recommendations": ["<what to monitor going forward>"]
  }}
}}

ANALYSIS INSTRUCTIONS:
- Compare methods based on method_signature (method name + hierarchy level)
- Only flag methods where file2 time > file1 time for degradations (at least 10% increase)
- For new methods, file1 times should be empty
- Calculate time differences as file2 - file1
- Analyze CPU vs Total time ratios to identify I/O vs compute issues
- Consider hierarchy levels when assessing impact (higher level = more critical)
- Provide intelligent root cause analysis based on method names and timing patterns
- Focus on actionable insights that can drive optimization efforts

Begin analysis now:
"""

        try:
            if not self.ai_clients:
                raise ValueError("No OpenAI clients initialized")

            messages = [
                {
                    "role": "system",
                    "content": "You are an expert performance analyst. Provide detailed, actionable callstack performance analysis in valid JSON format.",
                },
                {"role": "user", "content": prompt},
            ]

            llm_response = self._make_api_request_with_retry(messages)
            self.llm_insights = llm_response
            return llm_response

        except Exception as e:
            raise ValueError(f"LLM API call failed: {str(e)}")

    def _parse_llm_response(self, llm_response: str) -> List[Dict[str, Any]]:
        """Parse LLM JSON response into structured results."""
        try:
            # Extract JSON from response (handle potential markdown formatting)
            if "```json" in llm_response:
                json_start = llm_response.find("```json") + 7
                json_end = llm_response.find("```", json_start)
                json_content = llm_response[json_start:json_end].strip()
            elif "```" in llm_response:
                json_start = llm_response.find("```") + 3
                json_end = llm_response.find("```", json_start)
                json_content = llm_response[json_start:json_end].strip()
            else:
                json_content = llm_response.strip()

            # Parse JSON
            analysis_result = json.loads(json_content)

            # Convert to our standard format
            results = []
            for finding in analysis_result.get("detailed_findings", []):
                result = {
                    "CaseType": finding.get("case_type", ""),
                    "CallstackID": finding.get("callstack_id", ""),
                    "MethodName": finding.get("method_name", ""),
                    "HierarchyLevel": finding.get("hierarchy_level", 0),
                    "File1_TotalTime": finding.get("file1_total_time", ""),
                    "File2_TotalTime": finding.get("file2_total_time", ""),
                    "TimeDifference": finding.get("time_difference", ""),
                    "Severity": finding.get("severity", "medium"),
                    "RootCause": finding.get("root_cause", ""),
                    "BusinessImpact": finding.get("business_impact", ""),
                    "OptimizationRecommendation": finding.get("optimization_recommendation", ""),
                }
                results.append(result)

            # Store insights for later retrieval
            self.analysis_insights = analysis_result.get("insights", {})
            self.analysis_summary = analysis_result.get("analysis_summary", {})

            return results

        except json.JSONDecodeError as e:
            print(f"Failed to parse LLM JSON response: {e}")
            print(f"Raw response: {llm_response}")
            # Return empty results if parsing fails
            return []
        except Exception as e:
            print(f"Error processing LLM response: {e}")
            return []

    def _fallback_comparison(self) -> List[Dict[str, Any]]:
        """Fallback to basic deterministic comparison if LLM unavailable."""
        print("Using fallback deterministic analysis...")

        if self.file1_data is None or self.file2_data is None:
            raise ValueError("Data files must be loaded before comparison")

        results = []

        # Create method signature for comparison (method name + hierarchy level)
        self.file1_data['MethodSignature'] = self.file1_data['MethodName'] + '_L' + self.file1_data['HierarchyLevel'].astype(str)
        self.file2_data['MethodSignature'] = self.file2_data['MethodName'] + '_L' + self.file2_data['HierarchyLevel'].astype(str)

        # Get method signatures
        file1_methods = set(self.file1_data["MethodSignature"].unique())
        file2_methods = set(self.file2_data["MethodSignature"].unique())
        common_methods = file1_methods.intersection(file2_methods)

        # Find performance degradations in common methods
        for method_sig in common_methods:
            file1_entry = self.file1_data[self.file1_data["MethodSignature"] == method_sig].iloc[0]
            file2_entry = self.file2_data[self.file2_data["MethodSignature"] == method_sig].iloc[0]

            # Check for performance degradation (>10% increase)
            time_diff = file2_entry["TotalTime_Parsed"] - file1_entry["TotalTime_Parsed"]
            if time_diff > 0 and (time_diff / file1_entry["TotalTime_Parsed"]) > 0.1:
                results.append({
                    "CaseType": "3 - Performance Degradation",
                    "CallstackID": file1_entry["CallstackID"],
                    "MethodName": file1_entry["MethodName"],
                    "HierarchyLevel": file1_entry["HierarchyLevel"],
                    "File1_TotalTime": file1_entry["TotalTime_Raw"],
                    "File2_TotalTime": file2_entry["TotalTime_Raw"],
                    "TimeDifference": f"+{time_diff:.1f}ms",
                    "Severity": self._determine_severity(time_diff, file1_entry["TotalTime_Parsed"]),
                    "RootCause": "Performance degradation detected",
                    "BusinessImpact": "Potential user experience impact",
                    "OptimizationRecommendation": f"Investigate {file1_entry['MethodName']} performance"
                })

        # Find new methods (present in file2 but not file1)
        new_methods = file2_methods - file1_methods
        for method_sig in new_methods:
            file2_entry = self.file2_data[self.file2_data["MethodSignature"] == method_sig].iloc[0]
            
            results.append({
                "CaseType": "1 - New Method",
                "CallstackID": file2_entry["CallstackID"],
                "MethodName": file2_entry["MethodName"],
                "HierarchyLevel": file2_entry["HierarchyLevel"],
                "File1_TotalTime": "",
                "File2_TotalTime": file2_entry["TotalTime_Raw"],
                "TimeDifference": f"+{file2_entry['TotalTime_Parsed']:.1f}ms",
                "Severity": self._determine_severity(file2_entry["TotalTime_Parsed"], 0),
                "RootCause": "New method introduced",
                "BusinessImpact": "Additional processing time",
                "OptimizationRecommendation": f"Review necessity of {file2_entry['MethodName']}"
            })

        return results

    def _determine_severity(self, time_diff: float, baseline_time: float) -> str:
        """Determine severity level based on time difference."""
        if baseline_time == 0:
            baseline_time = 1  # Avoid division by zero
            
        percentage_increase = (time_diff / baseline_time) * 100
        
        if percentage_increase >= 100 or time_diff >= 1000:  # 100% increase or 1+ second
            return "critical"
        elif percentage_increase >= 50 or time_diff >= 500:   # 50% increase or 500+ ms
            return "high"
        elif percentage_increase >= 25 or time_diff >= 100:   # 25% increase or 100+ ms
            return "medium"
        else:
            return "low"

    def export_results_to_csv(self) -> str:
        """
        Export LLM-enhanced comparison results to CSV format.

        Returns:
            CSV string with enhanced comparison results
        """
        if not self.comparison_results:
            return "CaseType,CallstackID,MethodName,HierarchyLevel,File1_TotalTime,File2_TotalTime,TimeDifference,Severity,RootCause,BusinessImpact,OptimizationRecommendation\n"

        # Convert results to DataFrame with enhanced columns
        df = pd.DataFrame(self.comparison_results)

        # Sort by severity and case type
        severity_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
        if "Severity" in df.columns:
            df["severity_order"] = df["Severity"].map(severity_order).fillna(2)
        else:
            df["severity_order"] = 2
        df = df.sort_values(["severity_order", "CaseType", "CallstackID", "HierarchyLevel"])
        df = df.drop("severity_order", axis=1)

        # Export to CSV string
        output = io.StringIO()
        df.to_csv(output, index=False)
        csv_content = output.getvalue()
        output.close()

        return csv_content

    def get_summary_stats(self) -> Dict[str, Any]:
        """
        Get enhanced summary statistics with LLM insights.

        Returns:
            Dictionary with summary statistics and LLM analysis
        """
        if not self.comparison_results:
            return {
                "total_issues": 0,
                "new_methods": 0,
                "performance_degradations": 0,
                "callstacks_analyzed": 0,
                "severity_breakdown": {},
                "llm_enabled": self.llm_enabled,
            }

        df = pd.DataFrame(self.comparison_results)

        # Calculate severity breakdown
        severity_breakdown = {}
        if "Severity" in df.columns:
            severity_breakdown = df["Severity"].value_counts().to_dict()

        stats = {
            "total_issues": len(df),
            "new_methods": len(df[df["CaseType"] == "1 - New Method"]),
            "performance_degradations": len(df[df["CaseType"] == "3 - Performance Degradation"]),
            "callstacks_analyzed": len(df["CallstackID"].unique()),
            "severity_breakdown": severity_breakdown,
            "llm_enabled": self.llm_enabled,
        }

        # Add LLM insights if available
        if hasattr(self, "analysis_summary"):
            stats["llm_summary"] = self.analysis_summary
        if hasattr(self, "analysis_insights"):
            stats["llm_insights"] = self.analysis_insights

        return stats

    def get_llm_insights(self) -> Dict[str, Any]:
        """
        Get detailed LLM insights and recommendations.

        Returns:
            Dictionary with LLM analysis insights
        """
        if not self.llm_enabled:
            return {
                "available": False,
                "message": "LLM analysis not available. Please provide OpenAI API key.",
            }

        insights = {
            "available": True,
            "analysis_summary": getattr(self, "analysis_summary", {}),
            "insights": getattr(self, "analysis_insights", {}),
            "raw_response": getattr(self, "llm_insights", ""),
        }

        return insights

    def get_optimization_recommendations(self) -> List[str]:
        """
        Get prioritized optimization recommendations from LLM analysis.

        Returns:
            List of optimization recommendations
        """
        if not self.llm_enabled or not hasattr(self, "analysis_insights"):
            return ["LLM analysis not available for detailed recommendations"]

        insights = self.analysis_insights
        recommendations = []

        # Add prioritized recommendations
        if "optimization_priorities" in insights:
            recommendations.extend(insights["optimization_priorities"])

        # Add method-specific recommendations from detailed findings
        for result in self.comparison_results:
            if "OptimizationRecommendation" in result and result["OptimizationRecommendation"]:
                rec = f"[{result['MethodName']}] {result['OptimizationRecommendation']}"
                if rec not in recommendations:
                    recommendations.append(rec)

        return recommendations or ["No specific recommendations available"]


# Backward compatibility alias
CallstackComparator = LLMCallstackComparator
