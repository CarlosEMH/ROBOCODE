DECLARE steps : int
DECLARE turn : bool
steps = 0
turn = true
L1:
t1 = steps < 2
IF_TRUE t1 GOTO L2
GOTO L3
L2:
IF_TRUE turn GOTO L4
GOTO L5
L4:
MOVE
GOTO L6
L5:
TURN_RIGHT
L6:
t2 = steps + 1
steps = t2
GOTO L1
L3:
DECLARE turn$1 : bool
turn$1 = false
IF_TRUE turn$1 GOTO L8
GOTO L7
L7:
TURN_RIGHT
L8:
MOVE
PRINT steps
