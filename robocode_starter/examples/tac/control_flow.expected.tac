DECLARE steps : int
DECLARE can_move : bool
steps = 0
can_move = true
L1:
t1 = steps < 3
IF_TRUE t1 GOTO L4
GOTO L3
L4:
IF_TRUE can_move GOTO L2
GOTO L3
L2:
MOVE
t2 = steps + 1
steps = t2
GOTO L1
L3:
t3 = steps == 3
IF_TRUE t3 GOTO L5
GOTO L6
L5:
TURN_RIGHT
GOTO L7
L6:
TURN_LEFT
L7:
PRINT steps
