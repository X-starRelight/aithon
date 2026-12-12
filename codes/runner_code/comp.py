import py_compile, shutil, os

# with open('./Runner.py', 'r') as f:
#     text = f.read()
#     text.replace('folder = pathlib.Path(__file__).parent.parent.resolve()', 'folder = pathlib.Path(__file__).parent.resolve()')

# with open('./Runner_.py', 'w') as f:
#     f.write(text)

_ = py_compile.compile('./Runner.py')
print(_)

shutil.move('./__pycache__/Runner.cpython-313.pyc', './Runner.cpython-313.pyc')

os.rmdir('./__pycache__/')

# os.remove('./Runner_.py')