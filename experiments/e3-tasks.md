### 0
```python
x=[5,35,12,14]
print(sum(x[1:-1])*len(x[::2]))
```

### 1
```python
s='abracadabra'
print(s[2::2].upper().count('i'))
```

### 2
```python
d={}
for k in range(32):
    d[k%2]=d.get(k%2,0)+k
print(max(d.values())-min(d.values()))
```

### 3
```python
a=[17,31,37]
b=a
b+= [15]
a=a[:2]
print(len(b)+sum(a))
```

### 4
```python
print(sorted([40,10,6,36],key=lambda v:(v%2,-v))[1])
```

### 5
```python
n=29
r=0
while n>0:
    r=r*10+n%10
    n//= 3
print(r)
```

### 6
```python
x=[17,5,3,5]
print(sum(x[1:-1])*len(x[::2]))
```

### 7
```python
s='banana'
print(s[0::2].upper().count('s'))
```

### 8
```python
d={}
for k in range(38):
    d[k%5]=d.get(k%5,0)+k
print(max(d.values())-min(d.values()))
```

### 9
```python
a=[15,15,20]
b=a
b+= [4]
a=a[:2]
print(len(b)+sum(a))
```

### 10
```python
print(sorted([11,35,17,13],key=lambda v:(v%5,-v))[1])
```

### 11
```python
n=7
r=0
while n>0:
    r=r*10+n%10
    n//= 2
print(r)
```

### 12
```python
x=[40,37,10,29]
print(sum(x[1:-1])*len(x[::2]))
```

### 13
```python
s='onomatopoeia'
print(s[0::2].upper().count('s'))
```

### 14
```python
d={}
for k in range(15):
    d[k%3]=d.get(k%3,0)+k
print(max(d.values())-min(d.values()))
```

### 15
```python
a=[13,11,33]
b=a
b+= [2]
a=a[:2]
print(len(b)+sum(a))
```

### 16
```python
print(sorted([14,3,17,12],key=lambda v:(v%5,-v))[1])
```

### 17
```python
n=9
r=0
while n>0:
    r=r*10+n%10
    n//= 3
print(r)
```

### 18
```python
x=[9,7,11,3]
print(sum(x[1:-1])*len(x[::2]))
```

### 19
```python
s='programming'
print(s[2::2].upper().count('s'))
```

### 20
```python
d={}
for k in range(26):
    d[k%3]=d.get(k%3,0)+k
print(max(d.values())-min(d.values()))
```

### 21
```python
a=[19,26,38]
b=a
b+= [6]
a=a[:2]
print(len(b)+sum(a))
```

### 22
```python
print(sorted([6,30,7,7],key=lambda v:(v%2,-v))[1])
```

### 23
```python
n=8
r=0
while n>0:
    r=r*10+n%10
    n//= 2
print(r)
```

### 24
```python
x=[19,34,9,3]
print(sum(x[1:-1])*len(x[::2]))
```

### 25
```python
s='onomatopoeia'
print(s[1::2].upper().count('i'))
```

### 26
```python
d={}
for k in range(24):
    d[k%2]=d.get(k%2,0)+k
print(max(d.values())-min(d.values()))
```

### 27
```python
a=[35,2,20]
b=a
b+= [20]
a=a[:2]
print(len(b)+sum(a))
```

### 28
```python
print(sorted([19,29,8,36],key=lambda v:(v%3,-v))[1])
```

### 29
```python
n=35
r=0
while n>0:
    r=r*10+n%10
    n//= 2
print(r)
```
