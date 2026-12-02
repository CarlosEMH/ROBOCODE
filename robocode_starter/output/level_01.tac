DECLARE steps : int
steps = 0
L1:
t1 = steps < 3
IF_TRUE t1 GOTO L2
GOTO L3
L2:
MOVE
t2 = steps + 1
steps = t2
GOTO L1
L3:
TURN_RIGHT
steps = 0
L4:
t3 = steps < 2
IF_TRUE t3 GOTO L5
GOTO L6
L5:
MOVE
t4 = steps + 1
steps = t4
GOTO L4
L6:
PRINT steps
