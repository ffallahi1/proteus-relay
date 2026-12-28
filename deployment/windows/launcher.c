/* ProteusRelay.exe: starts start.pyw with the Python in its own folder. */
#include <stdio.h>
#include <wchar.h>
#include <windows.h>

int WINAPI wWinMain(HINSTANCE instance, HINSTANCE previous, PWSTR arguments, int show) {
    wchar_t root[32768], python[32768], command[32768];
    DWORD length = GetModuleFileNameW(NULL, root, 32768);
    wchar_t *slash = length && length < 32768 ? wcsrchr(root, L'\\') : NULL;
    if (!slash) return 1;
    *slash = 0;
    if (swprintf(python, 32768, L"%ls\\python\\pythonw.exe", root) < 0) return 1;
    if (swprintf(command, 32768, L"\"%ls\" -I -B \"%ls\\start.pyw\"", python, root) < 0) return 1;
    STARTUPINFOW startup = {.cb = sizeof startup};
    PROCESS_INFORMATION process = {0};
    if (!CreateProcessW(python, command, NULL, NULL, FALSE, 0, NULL, root, &startup, &process)) {
        MessageBoxW(NULL, L"Extract the whole ZIP into one folder, then reopen Proteus Relay.",
                    L"Proteus Relay", MB_ICONERROR);
        return 1;
    }
    CloseHandle(process.hThread);
    CloseHandle(process.hProcess);
    return 0;
}
