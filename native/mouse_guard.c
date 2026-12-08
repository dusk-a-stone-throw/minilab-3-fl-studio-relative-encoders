#define Py_LIMITED_API 0x030C0000
#define WIN32_LEAN_AND_MEAN
#include <Python.h>
#include <windows.h>

static PyObject *primary_button_down(PyObject *module, PyObject *unused) {
    (void)module;
    (void)unused;
    int primary = GetSystemMetrics(SM_SWAPBUTTON) ? VK_RBUTTON : VK_LBUTTON;
    return PyBool_FromLong((GetAsyncKeyState(primary) & 0x8000) != 0);
}

static PyMethodDef methods[] = {
    {"primary_button_down", primary_button_down, METH_NOARGS,
     "Return whether the logical primary mouse button is held."},
    {NULL, NULL, 0, NULL},
};

static PyModuleDef_Slot slots[] = {
    {Py_mod_multiple_interpreters, Py_MOD_PER_INTERPRETER_GIL_SUPPORTED},
    {0, NULL},
};

static struct PyModuleDef definition = {
    .m_base = PyModuleDef_HEAD_INIT,
    .m_name = "_minilab3_mouse",
    .m_size = 0,
    .m_methods = methods,
    .m_slots = slots,
};

PyMODINIT_FUNC PyInit__minilab3_mouse(void) {
    return PyModuleDef_Init(&definition);
}
