# backend/utils.py
import os

def read_file(filepath: str) -> str:
    with open(filepath, 'r') as file:
        return file.read()

def write_file(filepath: str, contents: str) -> None:
    with open(filepath, 'w') as file:
        file.write(contents)

# Example usage:
# content = read_file("example.txt")
# print(content)
# write_file("output.txt", "Hello, world!")
