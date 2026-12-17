
import sys

def read_utf16le():
    try:
        with open('pipeline_output.txt', 'r', encoding='utf-16le') as f:
            print(f.read())
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    read_utf16le()
