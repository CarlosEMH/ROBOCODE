DECLARE ready : bool
DECLARE blocked : bool
ready = true
IF_TRUE false GOTO L2
GOTO L4
L4:
IF_TRUE ready GOTO L1
GOTO L2
L1:
t1 = true
GOTO L3
L2:
t1 = false
L3:
blocked = t1
PRINT blocked
