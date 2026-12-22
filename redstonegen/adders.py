from .circuit import Circuit
from .gates import AND, OR, XOR


def half_adder() -> Circuit:
    c = Circuit()
    xor_g = XOR()
    and_g = AND()

    c.merge(xor_g, offset=(0, 0, 0),  port_prefix="sum_")
    c.merge(and_g, offset=(0, 0, 8),  port_prefix="carry_")

    c.set_port("a_xor", *c.ports["sum_in_a_raw"])
    c.set_port("b_xor", *c.ports["sum_in_b_raw"])
    c.set_port("a_and", *c.ports["carry_in_a"])
    c.set_port("b_and", *c.ports["carry_in_b"])
    c.set_port("sum",   *c.ports["sum_out"])
    c.set_port("carry", *c.ports["carry_out"])
    return c


def full_adder() -> Circuit:
    c = Circuit()
    xor_ab   = XOR()
    xor_sum  = XOR()
    and_ab   = AND()
    and_cinx = AND()
    or_cout  = OR()

    c.merge(xor_ab,   offset=(0,  0, 0),  port_prefix="xab_")
    c.merge(xor_sum,  offset=(20, 0, 0),  port_prefix="xsum_")
    c.merge(and_ab,   offset=(0,  0, 10), port_prefix="aab_")
    c.merge(and_cinx, offset=(20, 0, 10), port_prefix="acx_")
    c.merge(or_cout,  offset=(40, 0, 5),  port_prefix="or_")

    c.set_port("A_into_xab",  *c.ports["xab_in_a_raw"])
    c.set_port("A_into_aab",  *c.ports["aab_in_a"])
    c.set_port("B_into_xab",  *c.ports["xab_in_b_raw"])
    c.set_port("B_into_aab",  *c.ports["aab_in_b"])
    c.set_port("Cin_into_xsum", *c.ports["xsum_in_b_raw"])
    c.set_port("Cin_into_acx",  *c.ports["acx_in_a"])
    c.set_port("S",    *c.ports["xsum_out"])
    c.set_port("Cout", *c.ports["or_out"])
    return c
