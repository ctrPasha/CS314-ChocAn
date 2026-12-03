<<<<<<< HEAD
import unittest
from unittest.mock import patch
from terminals.main import get_option

class TestMain(unittest.TestCase):
    
    @patch("builtins.input", return_value = "2")
    def test_valid_option(self, mock_input):
        result = get_option()
        self.assertEqual(result, 2)
    
    @patch("builtins.input", side_effect=["abc", "8", "5"])
    def test_invalid_option(self, mock_input):
        result = get_option()
        self.assertEqual(result, 5)
        
    @patch("builtins.input", return_value="-1")
    def test_negative_option(self, mock_input):
        with patch("builtins.input", side_effect=["-1", "3"]):
            result = get_option()
            
            self.assertEqual(result, 3)
            
if __name__ == "__main__":
    unittest.main()
=======
import pytest

def main():
    pytest.main([
        "tests/controllers_tests",
        "-v"
    ])

if __name__ == "__main__":
    main()
>>>>>>> ec1085f7d90a2b888875a178984b778619a9c1be
