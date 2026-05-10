"""Unit tests for Code Surgery Bot agents"""

import unittest
from unittest.mock import Mock, patch
from src.agents.logic_checker import LogicCheckerAgent
from src.agents.security_agent import SecurityAgent
from src.agents.style_agent import StyleAgent
from src.utils.ast_parser import ASTParser


class TestASTParser(unittest.TestCase):
    """Test AST parsing utilities"""
    
    def test_parse_python_functions(self):
        """Test parsing Python functions"""
        code = """
def hello_world():
    '''Say hello'''
    print("Hello")

def add(a, b):
    return a + b
"""
        result = ASTParser.parse_python(code)
        self.assertEqual(len(result["functions"]), 2)
        self.assertEqual(result["functions"][0]["name"], "hello_world")
    
    def test_parse_python_classes(self):
        """Test parsing Python classes"""
        code = """
class Calculator:
    '''A simple calculator'''
    
    def add(self, a, b):
        return a + b
"""
        result = ASTParser.parse_python(code)
        self.assertEqual(len(result["classes"]), 1)
        self.assertEqual(result["classes"][0]["name"], "Calculator")
    
    def test_detect_duplication(self):
        """Test code duplication detection"""
        agent = StyleAgent()
        code = """
x = 1
y = 2
x = 1
z = 3
x = 1
"""
        duplicates = agent.detect_duplication(code)
        self.assertGreater(len(duplicates), 0)


class TestLogicChecker(unittest.TestCase):
    """Test Logic Checker Agent"""
    
    @patch('src.models.llm_client.LLMClient')
    def test_check_code(self, mock_llm):
        """Test code checking"""
        mock_llm.return_value.generate_json.return_value = [
            {
                "line": 10,
                "severity": "HIGH",
                "title": "Null pointer dereference",
                "description": "Variable could be None",
                "fix": "if var is not None:"
            }
        ]
        
        agent = LogicCheckerAgent(mock_llm.return_value)
        code = "x = None\ny = x.method()"
        
        issues = agent.check(code, "test.py")
        self.assertGreater(len(issues), 0)


if __name__ == "__main__":
    unittest.main()
