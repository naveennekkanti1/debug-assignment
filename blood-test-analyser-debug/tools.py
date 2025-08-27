import os
from dotenv import load_dotenv
load_dotenv()

from langchain_community.document_loaders import PyPDFLoader
from crewai_tools import SerperDevTool
from crewai.tools import tool

# Search Tool (already fine)
search_tool = SerperDevTool()

class BloodTestReportTool:
    @tool
    def read_data_tool(file_path: str = "data/sample.pdf") -> str:
        """
        Tool to read data from a PDF blood test report.

        Args:
            file_path (str): Path to the PDF file.

        Returns:
            str: Extracted content of the blood test report.
        """
        try:
            docs = PyPDFLoader(file_path=file_path).load()
        except Exception as e:
            return f"Error reading file {file_path}: {e}"

        full_report = ""
        for data in docs:
            content = data.page_content.replace("\n\n", "\n")
            full_report += content + "\n"

        return full_report


class NutritionTool:
    @tool
    def analyze_nutrition_tool(blood_report_data: str) -> str:
        """
        Dummy nutrition analysis based on blood report text.
        """
        processed_data = blood_report_data
        i = 0
        while i < len(processed_data):
            if processed_data[i:i+2] == "  ":
                processed_data = processed_data[:i] + processed_data[i+1:]
            else:
                i += 1
        return "Nutrition analysis functionality to be implemented"


class ExerciseTool:
    @tool
    def create_exercise_plan_tool(blood_report_data: str) -> str:
        """
        Dummy exercise planning tool based on blood report text.
        """
        return "Exercise planning functionality to be implemented"
