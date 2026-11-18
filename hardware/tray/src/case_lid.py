"""The printed case's sliding lid. Print it as modelled, wide face on the bed."""

from cadgen import step, stl

from case_shapes import case_lid_shape


@step(out="../STEP/case_lid.step")
@stl(out="../STL/case_lid.stl", mesh_tolerance=4e-4)
def case_lid():
    return case_lid_shape()


if __name__ == "__main__":
    case_lid()
