import subprocess
import sys

def compile_and_run(c_file, output_executable):
    print(f"Compiling {c_file} using GCC...")
    
    # 1. Run GCC to compile the C file
    # Equivalent to terminal command: gcc program.c -o program
    compile_result = subprocess.run(
        ["gcc", c_file, "-o", output_executable],
        capture_output=True,
        text=True
    )
    
    # Check if GCC failed to compile
    if compile_result.returncode != 0:
        print("❌ Compilation Failed!")
        print(compile_result.stderr)  # Print the error message from GCC
        sys.exit(1)
        
    print("✅ Compilation Successful. Running executable...\n")
    
    # 2. Run the compiled executable
    # "./program" on Linux/macOS or "program.exe" on Windows
    run_command = f"./{output_executable}" if sys.platform != "win32" else f"{output_executable}.exe"
    
    run_result = subprocess.run(
        [run_command],
        capture_output=True,
        text=True
    )
    
    # Print the output of your C program
    print("--- C Program Output ---")
    print(run_result.stdout)
    
    if run_result.stderr:
        print("--- Runtime Errors ---")
        print(run_result.stderr)

# Example Usage:
# This assumes you have a file named 'hello.c' in the same folder
compile_and_run("p.c", "a")
