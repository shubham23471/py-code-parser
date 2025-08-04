pip install tree-sitter-python
pip install tree-sitter : pip uninstall tree-sitter
pip install ray
pip install orjson

# Method 2
1. sudo apt install npm
cd grammars/tree-sitter-c-sharp

# First generate the parser
tree-sitter generate

# Then compile the shared library
# On Linux:
gcc -shared -fPIC -O2 \
    -I src \
    src/parser.c \
    src/scanner.c \
    -o libtree-sitter-c-sharp.so


# Codebase 
1. https://github.com/jellyfin/jellyfin
    size: 95M
    Num of files: 9.5K (git ls-files | xargs wc -l)
2. 

