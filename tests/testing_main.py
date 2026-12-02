import pytest

def main():
    pytest.main([
        "tests/controllers_tests",
        "-v"
    ])

if __name__ == "__main__":
    main()