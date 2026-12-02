DECLARE index : int
index = 0
L1:
t1 = index < 3
IF_TRUE t1 GOTO L2
GOTO L3
L2:
PRINT index
t2 = index + 1
index = t2
GOTO L1
L3:
