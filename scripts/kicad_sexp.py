import re,json

def parse(s):
 stack=[];root=None
 for t in re.findall(r'"(?:\\.|[^"\\])*"|[()]|[^\s()]+',s):
  if t=='(':
   n=[]
   if stack:stack[-1].append(n)
   else:root=n
   stack.append(n)
  elif t==')':stack.pop()
  else:stack[-1].append(t)
 return root

def dump(n):return '('+' '.join(map(dump,n))+')' if isinstance(n,list) else n

def get(n,key):return next((x for x in n if isinstance(x,list) and x and x[0]==key),None)
def all(n,key):return [x for x in n if isinstance(x,list) and x and x[0]==key]
def uq(s):return json.loads(s) if s.startswith('"') else s
