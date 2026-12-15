# Run from the repository root: python3 src/build.py
import shutil,re
core=open('src/core.js').read(); css=open('src/shared.css').read()
for f in('compositions.html','piece.html','home.html'):
    s=open('src/'+f).read()
    assert s.count('/*CORE*/')==1 and s.count('/*SHARED*/')==1
    open(f,'w').write(s.replace('/*CORE*/',core).replace('/*SHARED*/',css))
