Proteus Relay VERSION for Windows x64

This package was built on Linux. docs/VERIFICATION.md says what was tested on
Windows.

The program is not signed. Windows may warn about it or block it. Compare the
checksum with the one from your administrator before you allow it.

1. Extract the entire ZIP to a folder you control.
2. Open ProteusRelay.exe inside the extracted folder.
3. Choose Import profile and select the .upclient file issued by your administrator.
4. Enter the unlock code, select the server, and choose Connect.
5. Open Proxy details and configure your TCP application for SOCKS5 at the
   displayed local address. Select remote DNS inside the application.

The app protects only traffic explicitly sent to its local TCP proxy.
Choose Disconnect to terminate open streams. To uninstall, remove saved profiles
in the app, close it, then delete the extracted folder. Your administrator can
revoke the device even if the folder has already been removed.

More: docs/WINDOWS.md. Changes: docs/CHANGELOG.md. Licenses: LICENSE.txt and
the folder licenses.
