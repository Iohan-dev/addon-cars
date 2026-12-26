+++
claim = "327 vehicle types share 135 layouts. A layout stands for a kind of body: 26 two-seat cars share one, 27 four-door saloons another. The Vitello's is shared with one other type."
system = "seats"
level = "consistent"
build = "1.0.2.1"
vehicles = ["all 327 stock vehicles"]
scope = "any vehicle"
depends_on = ["SEA-004"]
affects = []
unknown = []

[[evidence]]
kind = "command"
run = '''python layout.py --users'''
expect = '''5633cf1b 7 seats 11 entries 27 [\s\S]*8b20ea40 6 seats 14 entries 26 [\s\S]*d9d664fe 2 seats 6 entries 2 [\s\S]*135 layouts used by 327 types; 147 in the file'''
+++

The number of seats includes places outside the car (`trans_ext_left`, `trans_ext_right`, `trans_ext_bonnet`), which the Vitello does not have: nobody can cling to it.
For a new vehicle this suggests choosing the stock layout of the same kind of body and shaping the joints to it. That it works is not tested yet (study 7).
12 of the 147 layouts are used by no type (`layout.py` tables against the type records). Nine name doors, handles and seats as on cars, vans and a bus with 14 seats, three only seats. Three of them (`663e0a6f`, `7f243a80`, `88df717d`) also name joints we have no name for. Nothing in them is needed for a car, and since no stock vehicle wears them, don't choose one.
