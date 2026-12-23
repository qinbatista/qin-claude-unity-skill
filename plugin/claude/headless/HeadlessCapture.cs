#if UNITY_EDITOR
// Records Play Mode to PNG and MP4 from an Editor started with -batchmode. No window opens.
// Copy this file into the disposable receiver project, outside any Editor folder.
using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using UnityEditor.Media;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.UIElements;

[DefaultExecutionOrder(32000)]
public sealed class HeadlessCapture : MonoBehaviour
{
    // Null without the URP package.
    static readonly Type URP_CAMERA_DATA =
        Type.GetType("UnityEngine.Rendering.Universal.UniversalAdditionalCameraData, Unity.RenderPipelines.Universal.Runtime");

    static HeadlessCapture s_instance;
    static ScriptableObject s_view;

    readonly Queue<string> _shots = new();
    readonly List<PanelSettings> _panels = new();
    readonly List<Camera> _cameras = new();
    string _folder;
    RenderTexture _frame;
    RenderTexture _videoFrame;
    Texture2D _videoPixels;
    MediaEncoder _video;
    Camera _uiCamera;
    IList _stack;
    bool _hasFrame;

    /// <summary>Set Screen.width and Screen.height from the next frame on. Call it in Play Mode, also to rotate.</summary>
    /// <remarks>PlayModeWindow.SetCustomRenderingResolution opens a focused Game window even in batch mode.</remarks>
    public static void SetResolution(int width, int height)
    {
        const BindingFlags INSTANCE = BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic;
        Type _type = typeof(UnityEditor.Editor).Assembly.GetType("UnityEditor.HostView", true);
        MethodInfo _resize = null;
        for (Type _base = _type; _base != null && _resize == null; _base = _base.BaseType)
            _resize = _base.GetMethod("SetMainPlayModeViewSize", INSTANCE, null, new[] { typeof(Vector2) }, null);
        if (_resize == null) throw new MissingMethodException("This Unity version cannot resize the game without a window");
        if (!s_view)
        {
            // A view without a container window has native size state and nothing on screen.
            s_view = ScriptableObject.CreateInstance(_type);
            s_view.hideFlags = HideFlags.HideAndDontSave;
        }
        _resize.Invoke(s_view, new object[] { new Vector2(width, height) });
    }

    /// <summary>Start capturing in Play Mode. A video name also records every frame at a fixed rate and size.</summary>
    public static void Begin(string folder, string videoName = null, int fps = 30)
    {
        if (s_instance) throw new InvalidOperationException("Capture is already running");
        Directory.CreateDirectory(folder);
        var _host = new GameObject(nameof(HeadlessCapture));
        DontDestroyOnLoad(_host);
        s_instance = _host.AddComponent<HeadlessCapture>();
        s_instance.Open(folder, videoName, fps);
    }

    /// <summary>Save the current frame as folder/name.png. The file exists two frames later.</summary>
    public static void Shot(string name) => s_instance._shots.Enqueue(name);

    /// <summary>Finish the video and restore the redirected cameras and panels.</summary>
    public static void End()
    {
        if (s_instance) DestroyImmediate(s_instance.gameObject);
    }

    void Open(string folder, string videoName, int fps)
    {
        _folder = folder;
        _uiCamera = new GameObject("Overlay UI").AddComponent<Camera>();
        _uiCamera.transform.SetParent(transform, false);
        _uiCamera.enabled = false;
        _uiCamera.backgroundColor = Color.black;
        _uiCamera.cullingMask = 0;
        if (videoName == null) return;
        // The H.264 encoder needs even dimensions.
        int _width = Screen.width & ~1, _height = Screen.height & ~1;
        _videoFrame = new RenderTexture(_width, _height, 0, RenderTextureFormat.ARGB32);
        _videoPixels = new Texture2D(_width, _height, TextureFormat.RGBA32, false);
        Time.captureFramerate = fps;
        _video = new MediaEncoder(Path.Combine(folder, videoName + ".mp4"), new VideoTrackAttributes
        {
            frameRate = new MediaRational(fps), width = (uint)_width, height = (uint)_height,
            includeAlpha = false, bitRateMode = UnityEditor.VideoBitrateMode.High
        });
    }

    void LateUpdate()
    {
        // Unity draws cameras and panels with a target texture after LateUpdate, even without a Game view.
        if (_hasFrame) Save();
        ResizeFrame();
        RedirectOverlays();
        Camera _last = Camera.allCameras.Where(c => c != _uiCamera && (!c.targetTexture || _cameras.Contains(c)) && !IsStacked(c))
            .OrderBy(c => c.depth).LastOrDefault();
        _uiCamera.enabled = _uiCamera.cullingMask != 0 || !_last;
        if (_uiCamera.enabled && !Stack(_last))
        {
            _uiCamera.depth = _last ? _last.depth + 1 : 0;
            _uiCamera.clearFlags = _last ? CameraClearFlags.Depth : CameraClearFlags.SolidColor;
        }
        foreach (Camera _camera in Camera.allCameras)
        {
            if (_camera.targetTexture) continue;
            _camera.targetTexture = _frame;
            _cameras.Add(_camera);
        }
        _hasFrame = true;
    }

    void ResizeFrame()
    {
        if (_frame && _frame.width == Screen.width && _frame.height == Screen.height) return;
        RenderTexture _old = _frame;
        _frame = new RenderTexture(Screen.width, Screen.height, 24, RenderTextureFormat.ARGB32);
        foreach (PanelSettings _panel in _panels) _panel.targetTexture = _frame;
        foreach (Camera _camera in _cameras)
            if (_camera) _camera.targetTexture = _frame;
        if (_old) Destroy(_old);
    }

    static object Read(Component data, string property) => data.GetType().GetProperty(property).GetValue(data);

    static bool IsStacked(Camera camera)
    {
        Component _data = URP_CAMERA_DATA == null ? null : camera.GetComponent(URP_CAMERA_DATA);
        return _data && Read(_data, "renderType").ToString() == "Overlay";
    }

    static Component CameraData(Camera camera) =>
        camera.TryGetComponent(URP_CAMERA_DATA, out Component _data) ? _data : camera.gameObject.AddComponent(URP_CAMERA_DATA);

    // In URP every base camera clears the target, so overlay UI joins the last camera's stack.
    bool Stack(Camera last)
    {
        if (!last || URP_CAMERA_DATA == null || !GraphicsSettings.currentRenderPipeline) return false;
        Component _data = CameraData(last);
        PropertyInfo _type = URP_CAMERA_DATA.GetProperty("renderType");
        _type.SetValue(CameraData(_uiCamera), Enum.Parse(_type.PropertyType, "Overlay"));
        var _target = (IList)Read(_data, "cameraStack");
        if (_target == null) return false;
        if (_stack != _target) _stack?.Remove(_uiCamera);
        _stack = _target;
        if (!_stack.Contains(_uiCamera)) _stack.Add(_uiCamera);
        return true;
    }

    void RedirectOverlays()
    {
        // Overlay canvases and panels draw to the missing screen. Point them at the captured frame.
        foreach (Canvas _canvas in FindObjectsByType<Canvas>(FindObjectsSortMode.None))
        {
            if (_canvas.isRootCanvas && _canvas.renderMode == RenderMode.ScreenSpaceOverlay)
            {
                _canvas.renderMode = RenderMode.ScreenSpaceCamera;
                _canvas.worldCamera = _uiCamera;
                _canvas.planeDistance = 1;
            }
            if (_canvas.rootCanvas.worldCamera != _uiCamera) continue;
            foreach (CanvasRenderer _graphic in _canvas.GetComponentsInChildren<CanvasRenderer>())
                _uiCamera.cullingMask |= 1 << _graphic.gameObject.layer;
        }
        foreach (UIDocument _document in FindObjectsByType<UIDocument>(FindObjectsSortMode.None))
        {
            PanelSettings _panel = _document.panelSettings;
            if (!_panel || _panel.targetTexture) continue;
            _panels.Add(_panel);
            _panel.targetTexture = _frame;
        }
    }

    void Save()
    {
        if (_shots.Count > 0)
        {
            // RGB24 drops the camera's alpha, which would make the PNG transparent.
            var _pixels = new Texture2D(_frame.width, _frame.height, TextureFormat.RGB24, false);
            Read(_frame, _pixels);
            byte[] _png = _pixels.EncodeToPNG();
            while (_shots.Count > 0) File.WriteAllBytes(Path.Combine(_folder, _shots.Dequeue() + ".png"), _png);
            Destroy(_pixels);
        }
        if (_video == null) return;
        // After a rotation the frame is centered in the original video size.
        float _scale = Mathf.Min(_videoFrame.width / (float)_frame.width, _videoFrame.height / (float)_frame.height);
        int _width = Mathf.Max(1, (int)(_frame.width * _scale)), _height = Mathf.Max(1, (int)(_frame.height * _scale));
        RenderTexture _fitted = RenderTexture.GetTemporary(_width, _height, 0, RenderTextureFormat.ARGB32);
        Graphics.Blit(_frame, _fitted);
        RenderTexture.active = _videoFrame;
        GL.Clear(false, true, Color.black);
        RenderTexture.active = null;
        Graphics.CopyTexture(_fitted, 0, 0, 0, 0, _width, _height, _videoFrame, 0, 0,
            (_videoFrame.width - _width) / 2, (_videoFrame.height - _height) / 2);
        RenderTexture.ReleaseTemporary(_fitted);
        Read(_videoFrame, _videoPixels);
        _video.AddFrame(_videoPixels);
    }

    static void Read(RenderTexture source, Texture2D destination)
    {
        RenderTexture.active = source;
        destination.ReadPixels(new Rect(0, 0, source.width, source.height), 0, 0);
        destination.Apply();
        RenderTexture.active = null;
    }

    void OnDestroy()
    {
        if (_hasFrame) Save();
        _video?.Dispose();
        _stack?.Remove(_uiCamera);
        foreach (PanelSettings _panel in _panels)
            if (_panel) _panel.targetTexture = null;
        foreach (Camera _camera in _cameras)
            if (_camera) _camera.targetTexture = null;
        if (_video != null) Time.captureFramerate = 0;
        foreach (UnityEngine.Object _owned in new UnityEngine.Object[] { _frame, _videoFrame, _videoPixels })
            if (_owned) Destroy(_owned);
        s_instance = null;
    }
}
#endif
