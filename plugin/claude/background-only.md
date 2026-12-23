# Work without opening a window

The user works on this computer while you do. No Unity task may open a window, show a Dock icon or take focus, for any reason, including a screenshot or a video. `hooks/window_guard.py` refuses calls that would. If it refuses one, change the route below and never look for another visible launch. An Editor that the user opened stays untouched.

## Choose the command

| Need | Command |
| --- | --- |
| Import, compile, Editor method | `unity run <project> -- -executeMethod Type.Method`. It adds `-batchmode -quit`, so Play Mode ends before it starts. |
| Edit Mode or Play Mode tests | `unity test <project> --mode EditMode` or `PlayMode` |
| Build | `unity build <project> --target <target>` |
| Drive Play Mode, screenshots, video | The configured Editor binary with `-batchmode -projectPath <receiver> -executeMethod Type.Method -logFile <log>`, without `-quit` and without `-nographics`. End with `EditorApplication.Exit(code)`. |
| Several commands in one live Editor | `unity open <receiver> --batchmode`, then `unity command`, then `unity close <receiver>` |
| Built desktop player | Its binary with `-batchmode` |
| iOS simulator, Android emulator | The iOS Simulator tool or `xcrun simctl`; `emulator -no-window` |

Run each in a tagged Cache workspace as [Unity CLI](../skills/unity-code-skill/references/unity-cli.md#unity-cli-and-recording-output-locations) describes, on a disposable receiver when the user has the project open. Write `-batchmode` literally on the command line.

## Know what batch mode changes

Measured on macOS with Unity 6000.3.6f1 and 6000.7.0f1:

- Play Mode runs with the GPU, and cameras and panels with a target texture render.
- `ScreenCapture` returns null and writes no file. `WaitForEndOfFrame` never resumes, so wait with `yield return null`.
- `Screen` stays at 640 × 480 until you set it.
- `PlayModeWindow.SetCustomRenderingResolution` and `EditorWindow.GetWindow` open a real window that takes focus, even with `-batchmode`.

## Capture screenshots and video

Copy [HeadlessCapture.cs](headless/HeadlessCapture.cs) into the receiver outside any `Editor` folder. In Play Mode, from a coroutine:

```csharp
HeadlessCapture.SetResolution(1920, 1080);      // applies on the next frame; call again to rotate
yield return null; yield return null;
HeadlessCapture.Begin(folder, "play", 30);      // omit the name for screenshots only
HeadlessCapture.Shot("menu");                   // folder/menu.png, written two frames later
HeadlessCapture.End();                          // finishes folder/play.mp4
```

It covers Built-in and URP cameras, camera stacks, overlay canvases and UI Toolkit panels. HDRP is untested. While it runs, cameras and panels draw to a texture and overlay canvases use a camera, so read `renderMode` or `targetTexture` before `Begin` if the case checks them. With a video, game time advances by a fixed step per frame; time network waits with `Time.realtimeSinceStartup`.

Click through the game with `EventSystem.RaycastAll` and `ExecuteEvents`, or with Input System test events. Look at the saved PNG before you report a result.

If a check truly has no windowless route, finish the rest and name that one step. Do not open the window.
