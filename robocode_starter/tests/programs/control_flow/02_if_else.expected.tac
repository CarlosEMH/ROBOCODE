DECLARE door_open : bool
door_open = false
IF_TRUE door_open GOTO L1
GOTO L2
L1:
PRINT 1
GOTO L3
L2:
PRINT 0
L3:
