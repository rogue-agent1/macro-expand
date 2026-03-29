#!/usr/bin/env python3
"""macro_expand - Hygienic macro expander with quasi-quotation."""
import sys, json, re, copy
from collections import defaultdict

class MacroSystem:
    def __init__(self):
        self.macros = {}
        self.gensym_counter = 0
    
    def gensym(self, prefix="__g"):
        self.gensym_counter += 1
        return f"{prefix}_{self.gensym_counter}"
    
    def define_macro(self, name, params, template):
        self.macros[name] = {"params": params, "template": template}
    
    def expand(self, expr):
        if isinstance(expr, str):
            # Check for simple macro invocation: name(args)
            m = re.match(r'(\w+)!\((.*)\)', expr)
            if m:
                name, args_str = m.group(1), m.group(2)
                if name in self.macros:
                    macro = self.macros[name]
                    args = [a.strip() for a in args_str.split(",")] if args_str else []
                    return self._apply(macro, args)
            return expr
        if isinstance(expr, list):
            return [self.expand(e) for e in expr]
        if isinstance(expr, dict):
            if "macro" in expr:
                name = expr["macro"]
                args = expr.get("args", [])
                if name in self.macros:
                    return self._apply(self.macros[name], args)
            return {k: self.expand(v) for k, v in expr.items()}
        return expr
    
    def _apply(self, macro, args):
        template = copy.deepcopy(macro["template"])
        bindings = {}
        for p, a in zip(macro["params"], args):
            bindings[p] = a
        return self._substitute(template, bindings)
    
    def _substitute(self, template, bindings):
        if isinstance(template, str):
            for k, v in bindings.items():
                template = template.replace(f"${k}", str(v))
            # Hygienic: replace __fresh with gensym
            while "__fresh" in template:
                template = template.replace("__fresh", self.gensym(), 1)
            return template
        if isinstance(template, list):
            return [self._substitute(t, bindings) for t in template]
        if isinstance(template, dict):
            return {k: self._substitute(v, bindings) for k, v in template.items()}
        return template
    
    def expand_all(self, code):
        prev = None
        current = code
        for _ in range(100):
            expanded = self.expand(current)
            if expanded == prev: break
            prev = current
            current = expanded
        return current

def main():
    ms = MacroSystem()
    
    ms.define_macro("swap", ["a", "b"], "__fresh = $a; $a = $b; $b = __fresh")
    ms.define_macro("max", ["x", "y"], "$x if $x > $y else $y")
    ms.define_macro("unless", ["cond", "body"], "if not ($cond): $body")
    ms.define_macro("repeat", ["n", "body"], "; ".join(["$body"] * 3))
    ms.define_macro("log", ["msg"], 'print(f"[LOG] $msg")')
    
    tests = [
        "swap!(x, y)",
        "max!(a, b)",
        "unless!(done, keep_going())",
        "log!(starting computation)",
    ]
    
    print("Macro expansion demo\n")
    for t in tests:
        expanded = ms.expand_all(t)
        print(f"  {t}")
        print(f"    => {expanded}\n")
    
    # Dict-based AST macros
    ast_macro = {"macro": "swap", "args": ["left", "right"]}
    print(f"  AST macro: {ms.expand_all(ast_macro)}")
    
    # Hygienic: multiple swap expansions get different gensyms
    e1 = ms.expand("swap!(a, b)")
    e2 = ms.expand("swap!(c, d)")
    print(f"\n  Hygiene test:")
    print(f"    swap!(a,b) => {e1}")
    print(f"    swap!(c,d) => {e2}")
    assert "__g_" in e1 and "__g_" in e2

if __name__ == "__main__":
    main()
