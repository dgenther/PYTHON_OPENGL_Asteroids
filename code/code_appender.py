import os

def find_files(directory):
    """Find all files in the given directory."""
    if not os.path.isdir(directory):
        raise NotADirectoryError(f"The path {directory} is not a directory.")
    
    return [os.path.join(directory, f) for f in os.listdir(directory) if os.path.isfile(os.path.join(directory, f))]

def read_file(file_path):
    """Read the content of a file."""
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"The file {file_path} does not exist.")
    
    with open(file_path, 'r') as file:
        return file.read()

if __name__ == "__main__":
    # Get the directory where the script is located
    script_dir = os.path.dirname(os.path.abspath(__file__))

    # Define paths relative to the script's directory
    parent_dir = os.path.join(script_dir, '..')
    shaders_dir = os.path.join(script_dir, '..', 'Shaders')
    output_file = os.path.join(script_dir, 'appended_code.txt')

    # Resolve relative paths to absolute paths
    parent_dir = os.path.abspath(parent_dir)
    shaders_dir = os.path.abspath(shaders_dir)

    # Find files in the parent and Shaders directories
    py_file_list = find_files(parent_dir)
    glsl_file_list = find_files(shaders_dir)

    with open(output_file, 'w') as f:
        for file in py_file_list:
            try:
                # Use relative path from script_dir for writing to file
                rel_path = os.path.relpath(file, script_dir)
                f.write(rel_path.lstrip("..\\").lstrip(".\\") + ":\n\n")
                f.write(read_file(file) + "\n\n\n\n")
            except Exception as e:
                print(f"Error reading {file}: {e}")
        for file in glsl_file_list:
            if os.path.basename(file) == "code_appender.py":
                continue
            try:
                rel_path = os.path.relpath(file, script_dir)
                f.write(rel_path.lstrip("..\\").lstrip(".\\") + ":\n\n")
                f.write(read_file(file) + "\n\n\n\n")
            except Exception as e:
                print(f"Error reading {file}: {e}")