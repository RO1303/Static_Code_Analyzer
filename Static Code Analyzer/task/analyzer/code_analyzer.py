import ast
import os
import re
import sys


err_dict = {"S001": "Too long",
            "S002": "Indentation not a multiple of four",
            "S003": "Unnecessary semicolon after a statement",
            "S004": "Less than two spaces before inline comments",
            "S005": "TODO found",
            "S006": "More than two blank lines preceding code line"}
#  "S007": "Too many spaces after construction_name (def or class)",
#  "S008": "Class name class_name should be written in CamelCase",
#  "S009": "Function name function_name should be written in snake_case"}


class Analyzer(ast.NodeVisitor):
    def __init__(self, filename):
        self.filename = filename
        self.memory_S011 = []

    def visit_FunctionDef(self, node):
        defaults = [type(d) for d in node.args.defaults]
        for a in node.args.args:
            if not is_snake_case(a.arg):
                print(f"{self.filename}: Line {node.lineno}: S010 Argument name '{a.arg}' should be written in snake_case")
        for d in node.args.defaults:
            if not isinstance(d, ast.Constant):
                print(f"{self.filename}: Line {node.lineno}: S012 The default argument value is mutable")
        self.generic_visit(node)  # traverse also functions within functions

    def visit_Name(self, node):
        if not is_snake_case(node.id) and node.id not in self.memory_S011:
            print(f"{self.filename}: Line {node.lineno}: S011 Variable '{node.id}' should be written in snake_case")
            self.memory_S011.append(node.id)
        self.generic_visit(node)  # traverse also nodes within nodes


def main():
    py_files = get_py_files(sys.argv[1])

    for py_file in py_files:
        blank_line_count = 0
        with open(py_file, "r") as testfile:
            for line_no, line in enumerate(testfile, start=1):
                line = line.strip("\n")
                # print(line_no, line)
                if line.strip() == "":
                    blank_line_count += 1
                else:
                    check_len(py_file, line_no, line)
                    check_indentation(py_file, line_no, line)
                    check_semicolon(py_file, line_no, line)
                    check_spaces_before_inline_comment(py_file, line_no, line)
                    check_for_todo_in_comments(py_file, line_no, line)
                    check_spaces_after_def_class(py_file, line_no, line)
                    check_class_name(py_file, line_no, line)
                    check_def_name(py_file, line_no, line)
                    if blank_line_count > 2:
                        print_err(py_file, line_no, "S006")
                    blank_line_count = 0

        analyzer = Analyzer(py_file)
        tree = ast.parse(open(py_file, "r").read())
        analyzer.visit(tree)


def check_def_name(py_file: str, line_no: int, line: str):
    re_def = re.compile(r"\s*def\s+[_a-zA-Z][_a-zA-Z0-9]*")
    re_match = re_def.match(line)
    if re_match:
        re_def_name = re.compile(r"\S+$")
        def_name = re_def_name.search(re_match.group()).group()
        # check def name for snake_case:
        # - first letter lowercase or _
        # - remaining letters lowercase or _
        re_snake_case = re.compile(r"[_a-z][_a-z0-9]*")
        if not re_snake_case.match(def_name):
            print(f"{py_file}: Line {line_no}: S009 Function name '{def_name}' should be written in snake_case")


def is_snake_case(check_str: str) -> bool:
    re_snake_case = re.compile(r"[_a-z][_a-z0-9]*")
    if re_snake_case.match(check_str):
        return True
    else:
        return False


def check_class_name(py_file: str, line_no: int, line: str):
    re_class = re.compile(r"\s*class\s+[_a-zA-Z][_a-zA-Z0-9]*")
    re_match = re_class.match(line)
    if re_match:
        re_class_name = re.compile(r"\S+$")
        class_name = re_class_name.search(re_match.group()).group()
        # check class_name for CamelCase:
        # - first letter uppercase
        # - remaining letters upper or lowercase
        re_camel_case = re.compile(r"[A-Z][a-zA-Z]*")
        if not re_camel_case.match(class_name):
            print(f"{py_file}: Line {line_no}: S008 Class name '{class_name}' should be written in CamelCase")


def check_spaces_after_def_class(py_file: str, line_no: int, line: str):
    re_def_or_class = re.compile(r"\s*(def|class)\s+")
    re_match = re_def_or_class.match(line)
    if re_match:
        match_str = re_match.group()
        re_spaces = re.compile(r"\s+$")
        re_match_spaces = re_spaces.search(match_str)
        if len(re_match_spaces.group()) > 1:
            print(f"{py_file}: Line {line_no}: S007 Too many spaces after '{match_str.strip()}'")


def get_py_files(path: str) -> list[str]:
    py_filepaths = []
    if not os.path.exists(path):
        return []
    if os.path.isfile(path):
        py_filepaths.append(path)
    else:
        for root, dirs, files in os.walk(path):
            for file in files:
                if file.endswith(".py"):
                    py_filepaths.append(os.path.join(root, file))
    return py_filepaths


def check_for_todo_in_comments(py_file: str, line_no: int, line: str):
    contains_comment, ch_no = check_for_inline_comment(line)
    if contains_comment:
        line = line[ch_no + 1:]
        pos = line.lower().find("todo")
        if pos >= 0:
            print_err(py_file, line_no, "S005")


def check_spaces_before_inline_comment(py_file: str, line_no: int, line: str):
    contains_comment, ch_no = check_for_inline_comment(line)
    # two cases:
    # a) line with just a comment at the beginning of the line
    # b) line contains statement and comment
    if contains_comment:
        if line.strip()[0] != "#":  # not case a
            # strip comment
            line = line[:ch_no]
            # check for two spaces at the end
            if not line.endswith("  "):
                print_err(py_file, line_no, "S004")


def check_for_inline_comment(line: str):
    # comment is remaining part of line after #-sign
    # unless the #-sign is within a string literal
    mode = 0  # string mode off
    prev_ch = ""
    for ch_no, ch in enumerate(line):
        if ch in ["\"", "\'"] and prev_ch != "\\":
            if mode == 1:
                mode = 0  # switch off string mode
            elif mode == 0:
                mode = 1  # switch on string mode
        if ch == "#" and mode == 0:
            return True, ch_no
        prev_ch = ch
    return False, -1


def strip_single_inline_comment(line: str):
    contains_comment, ch_no = check_for_inline_comment(line)
    if contains_comment:
        line = line[:ch_no]
    return line


def check_semicolon(py_file: str, line_no, line):
    line = strip_single_inline_comment(line).strip()
    if len(line) > 0 and line[-1] == ";":
        print_err(py_file, line_no, "S003")


def check_indentation(py_file: str, line_no: int, line: str):
    if line.startswith(" "):
        count_space = 0
        character = line[0]
        while character == " ":
            count_space += 1
            character = line[count_space]
        if count_space % 4 != 0:
            print_err(py_file, line_no, "S002")


def check_len(py_file: str, line_no: int, line: str):
    if len(line) > 79:
        print_err(py_file, line_no, "S001")


def print_err(py_file: str, line_no: int, code: str):
    print(f"{py_file}: Line {line_no}: {code} {err_dict[code]}")


if __name__ == "__main__":
    main()
