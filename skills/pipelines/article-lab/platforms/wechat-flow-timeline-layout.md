# WeChat Flow / Timeline Layout Skill

## Layout selection
- 2–4 nodes and average label <=12 CJK-equivalent units: `horizontal`
- 5–8 nodes and average label <=18: `u_left` or `u_right`, producing a sideways U/serpentine reading path
- >8 nodes, long labels, or more than two lines of explanation per node: `vertical`
- mixed long/short nodes: prefer `vertical`

## U layouts
`u_left` and `u_right` alternate node placement on opposite sides of each row, connecting with Unicode arrows and borders to create left-opening/right-opening sideways U turns. Implement with tables and inline styles, not SVG/JavaScript.

## Space principle
A flow is information layout, not decoration. Page width, node count, and label length choose the geometry; no label may be truncated for shape.
