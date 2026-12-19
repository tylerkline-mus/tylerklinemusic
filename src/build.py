# Run from the repository root: python3 src/build.py
import re
core=open('src/core.js').read(); css=open('src/shared.css').read()
# the store list uses the same styles as the works list
listcss=re.search(r'<style>\n(.*?)</style>',open('src/compositions.html').read(),re.S)[1]
for f in('compositions.html','piece.html','home.html','store.html','tell.html','performances.html'):
    s=open('src/'+f).read().replace('/*LISTCSS*/',listcss)
    assert s.count('/*CORE*/')==1 and s.count('/*SHARED*/')==1
    open(f,'w').write(s.replace('/*CORE*/',core).replace('/*SHARED*/',css))
