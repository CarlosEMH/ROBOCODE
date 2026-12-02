DECLARE steps : int
steps = 0
L1:
t1 = steps < 2
IF_TRUE t1 GOTO L2
GOTO L3
L2:
MOVE
t2 = steps + 1
steps = t2
GOTO L1
L3:
TURN_RIGHT
MOVE
PRINT steps
