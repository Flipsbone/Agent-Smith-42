
class Sandbox:
    def execute_code(self, code_str: str):

        keyword_blacklist = [
            "file",
            "quit",
            "eval",
            "exec"
        ]

        for keyword in keyword_blacklist:
            if keyword in code_str:
                raise (ValueError("BLACKLIST"))
        exec(code_str)


s = Sandbox()
code = """
print("Hello world")
"""

s.execute_code(code)