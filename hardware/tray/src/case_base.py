"""The printed case's base: the tray with walls, cable entries and vents."""

from cadgen import step, stl

from case_shapes import case_base_shape


@step(out="../STEP/case_base.step")
@stl(out="../STL/case_base.stl", mesh_tolerance=4e-4)
def case_base():
    return case_base_shape()


if __name__ == "__main__":
    case_base()
