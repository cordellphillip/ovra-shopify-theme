"""Rough strict-mode Liquid syntax check: catches what Shopify rejects on upload
(comparisons in render arguments, filters in for loops, stray tokens)."""
import re,glob
TOK=re.compile(r"\s*(?:(?P<str>'[^']*'|\"[^\"]*\")|(?P<num>-?\d+(?:\.\d+)?)|(?P<range>\()|(?P<rp>\))|(?P<dotdot>\.\.)|(?P<cmp>==|!=|<>|<=|>=|<|>|contains(?![\w-]))|(?P<id>[A-Za-z_][\w-]*\??)|(?P<dot>\.)|(?P<lb>\[)|(?P<rb>\])|(?P<pipe>\|)|(?P<colon>:)|(?P<comma>,)|(?P<eq>=))")
def lex(s):
    out=[];i=0;s=s.strip()
    while i<len(s):
        m=TOK.match(s,i)
        if not m or m.end()==i: raise ValueError(f'bad char {s[i:i+20]!r}')
        k=m.lastgroup; out.append((k,m.group(k))); i=m.end()
        while i<len(s) and s[i].isspace(): i+=1
    return out
class P:
    def __init__(s,t): s.t=t; s.i=0
    def peek(s,k=None):
        if s.i>=len(s.t): return None
        return s.t[s.i] if k is None else (s.t[s.i] if s.t[s.i][0]==k else None)
    def eat(s,k,v=None):
        x=s.peek()
        if not x or x[0]!=k or (v and x[1]!=v): raise ValueError(f'expected {k} {v or ""} got {x}')
        s.i+=1; return x
    def expr(s):
        x=s.peek()
        if not x: raise ValueError('expected expression')
        if x[0] in('str','num'): s.i+=1; return
        if x[0]=='range':
            s.i+=1; s.expr(); s.eat('dotdot'); s.expr(); s.eat('rp'); return
        if x[0]=='lb': s.i+=1; s.expr(); s.eat('rb')
        else: s.eat('id')
        while s.peek() and s.peek()[0] in('dot','lb'):
            if s.peek()[0]=='dot': s.i+=1; s.eat('id')
            else: s.i+=1; s.expr(); s.eat('rb')
    def filters(s):
        while s.peek('pipe'):
            s.i+=1; s.eat('id')
            if s.peek('colon'):
                s.i+=1; s.arg()
                while s.peek('comma'): s.i+=1; s.arg()
    def arg(s):
        if s.peek('id') and s.i+1<len(s.t) and s.t[s.i+1][0]=='colon':
            s.i+=2; s.expr()
        else: s.expr()
    def cond(s):
        s.expr()
        if s.peek('cmp'): s.i+=1; s.expr()
        while s.peek('id') and s.peek()[1] in('and','or'): s.i+=1; s.cond_one()
    def cond_one(s):
        s.expr()
        if s.peek('cmp'): s.i+=1; s.expr()
    def end(s):
        if s.i<len(s.t): raise ValueError(f'trailing {s.t[s.i:s.i+3]}')
def check(kind,markup):
    p=P(lex(markup))
    if kind=='out': p.expr(); p.filters(); p.end()
    elif kind in('if','elsif','unless'): p.cond(); p.end()
    elif kind=='assign': p.eat('id'); p.eat('eq'); p.expr(); p.filters(); p.end()
    elif kind=='echo': p.expr(); p.filters(); p.end()
    elif kind=='case': p.expr(); p.end()
    elif kind=='when':
        p.expr()
        while p.peek('comma') or (p.peek('id') and p.peek()[1]=='or'): p.i+=1; p.expr()
        p.end()
    elif kind in('for','tablerow'):
        p.eat('id'); p.eat('id','in'); p.expr()
        while p.peek():
            if p.peek('id') and p.peek()[1]=='reversed': p.i+=1; continue
            p.arg()
            if p.peek('comma'): p.i+=1
        p.end()
    elif kind=='render' and markup.strip()=='block':
        return
    elif kind=='render' or kind=='include':
        p.eat('str')
        if p.peek('id') and p.peek()[1] in('with','for'):
            p.i+=1; p.expr()
            if p.peek('id') and p.peek()[1]=='as': p.i+=1; p.eat('id')
        while p.peek('comma'):
            p.i+=1; p.arg()
        p.end()
    elif kind in('form','paginate','section','sections','layout','content_for','cycle','capture','increment','decrement'):
        pass
import sys
errs=[]
for f in sorted(glob.glob('**/*.liquid',recursive=True)):
    s=open(f).read()
    s=re.sub(r'\{%-?\s*(comment|raw|schema|doc)\s*-?%\}.*?\{%-?\s*end\1\s*-?%\}', lambda m: '\n'*m.group(0).count('\n'), s, flags=re.S)
    for m in re.finditer(r'\{%-?\s*(\w+)(.*?)-?%\}|\{\{-?(.*?)-?\}\}', s, re.S):
        ln=s.count('\n',0,m.start())+1
        try:
            if m.group(1):
                name,arg=m.group(1),m.group(2)
                if name=='liquid':
                    lines=arg.split('\n')
                    for k,line in enumerate(lines):
                        l=line.strip()
                        if not l or l.startswith('#'): continue
                        t,_,rest=l.partition(' ')
                        try: check(t,rest)
                        except ValueError as e: errs.append(f'{f}:{ln+k} [{t}] {e} :: {l[:90]}')
                else: check(name,arg)
            else: check('out',m.group(3))
        except ValueError as e:
            errs.append(f'{f}:{ln} {e} :: {(m.group(0))[:110]!r}')
print('\n'.join(errs) or 'Liquid strict syntax: clean')
sys.exit(1 if errs else 0)
