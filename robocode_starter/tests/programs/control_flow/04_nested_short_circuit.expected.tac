DECLARE step : int
DECLARE active : bool
step = 0
active = true
L1:
t1 = step < 4
IF_TRUE t1 GOTO L4
GOTO L3
L4:
IF_TRUE active GOTO L2
GOTO L3
L2:
t2 = step == 2
IF_TRUE t2 GOTO L5
GOTO L6
L5:
active = false
GOTO L7
L6:
MOVE
L7:
t3 = step + 1
step = t3
GOTO L1
L3:
PRINT step
