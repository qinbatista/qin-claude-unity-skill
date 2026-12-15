using System;
using System.IO;
using NUnit.Framework;
using UnityEditor;
using UnityEditor.Animations;
using UnityEngine;
using Object = UnityEngine.Object;

public sealed class UnityAssetReplacementCases
{
    private const ImportAssetOptions ReimportOptions = ImportAssetOptions.ForceSynchronousImport | ImportAssetOptions.ForceUpdate;
    private string _fixtureFolder;

    [SetUp]
    public void SetUp()
    {
        string run = Environment.GetEnvironmentVariable("UNITY_TASK_RUN");
        string assetTag = Environment.GetEnvironmentVariable("UNITY_TEST_ASSET_TAG");
        Assert.That(run, Is.Not.Null.And.Not.Empty);
        Assert.That(assetTag, Does.Match("^UnityTest_[a-f0-9]+$"));
        Assert.That(Path.GetFullPath(Application.dataPath), Is.EqualTo(Path.Combine(run, "receiver", "Assets")));

        string parent = $"Assets/{assetTag}";
        string folder = AssetDatabase.GenerateUniqueAssetPath($"{parent}/AssetReplacementFixtures");
        _fixtureFolder = AssetDatabase.GUIDToAssetPath(AssetDatabase.CreateFolder(parent, Path.GetFileName(folder)));
        Assert.That(_fixtureFolder, Is.EqualTo(folder));
    }

    [TearDown]
    public void TearDown()
    {
        if (string.IsNullOrEmpty(_fixtureFolder)) return;
        Assert.That(AssetDatabase.DeleteAsset(_fixtureFolder), Is.True);
        Assert.That(Directory.Exists(_fixtureFolder), Is.False);
        Assert.That(File.Exists($"{_fixtureFolder}.meta"), Is.False);
        _fixtureFolder = null;
    }

    [Test]
    public void ReplacingPngInPlacePreservesTheSerializedSpriteReference()
    {
        string imagePath = $"{_fixtureFolder}/Artwork.png";
        string prefabPath = $"{_fixtureFolder}/SpriteConsumer.prefab";
        File.WriteAllBytes(imagePath, EncodeColorPng(Color.red));
        AssetDatabase.ImportAsset(imagePath, ReimportOptions);
        TextureImporter importer = (TextureImporter)AssetImporter.GetAtPath(imagePath);
        importer.textureType = TextureImporterType.Sprite;
        importer.spriteImportMode = SpriteImportMode.Single;
        importer.isReadable = true;
        importer.textureCompression = TextureImporterCompression.Uncompressed;
        importer.SaveAndReimport();

        Sprite original = AssetDatabase.LoadAssetAtPath<Sprite>(imagePath);
        Assert.That(original, Is.Not.Null);
        Assert.That((Color32)original.texture.GetPixel(0, 0), Is.EqualTo((Color32)Color.red));
        Assert.That(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(original, out string originalGuid, out long originalFileId), Is.True);
        byte[] originalMetadata = File.ReadAllBytes($"{imagePath}.meta");

        GameObject root = new GameObject("Sprite Consumer");
        try
        {
            root.AddComponent<SpriteRenderer>().sprite = original;
            Assert.That(PrefabUtility.SaveAsPrefabAsset(root, prefabPath), Is.Not.Null);
        }
        finally
        {
            Object.DestroyImmediate(root);
        }

        byte[] replacement = EncodeColorPng(Color.green);
        File.WriteAllBytes(imagePath, replacement);
        AssetDatabase.ImportAsset(imagePath, ReimportOptions);
        Assert.That(File.ReadAllBytes(imagePath), Is.EqualTo(replacement));
        Assert.That(File.ReadAllBytes($"{imagePath}.meta"), Is.EqualTo(originalMetadata));
        Assert.That(Directory.GetFiles(_fixtureFolder, "*.png"), Has.Length.EqualTo(1));

        GameObject consumer = PrefabUtility.LoadPrefabContents(prefabPath);
        try
        {
            Sprite sprite = consumer.GetComponent<SpriteRenderer>().sprite;
            Assert.That(sprite, Is.Not.Null);
            Assert.That(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(sprite, out string guid, out long fileId), Is.True);
            Assert.That(guid, Is.EqualTo(originalGuid));
            Assert.That(fileId, Is.EqualTo(originalFileId));
            Assert.That((Color32)sprite.texture.GetPixel(0, 0), Is.EqualTo((Color32)Color.green));
        }
        finally
        {
            PrefabUtility.UnloadPrefabContents(consumer);
        }
    }

    [Test]
    public void ReplacingAnimationClipRebindsItsConsumerAndDeletesTheOldAsset()
    {
        string oldPath = $"{_fixtureFolder}/OldClip.anim";
        string newPath = $"{_fixtureFolder}/ReplacementClip.anim";
        string otherPath = $"{_fixtureFolder}/SharedClip.anim";
        string controllerPath = $"{_fixtureFolder}/Consumer.controller";

        AnimationClip oldClip = new AnimationClip();
        AssetDatabase.CreateAsset(oldClip, oldPath);
        string oldGuid = AssetDatabase.AssetPathToGUID(oldPath);
        Assert.That(oldGuid, Has.Length.EqualTo(32));
        Assert.That(File.Exists($"{oldPath}.meta"), Is.True);
        AnimatorController controller = AnimatorController.CreateAnimatorControllerAtPathWithClip(controllerPath, oldClip);
        AnimatorStateMachine stateMachine = controller.layers[0].stateMachine;
        AnimatorState defaultState = stateMachine.defaultState;
        Assert.That(AssetDatabase.GetAssetPath(defaultState.motion), Is.EqualTo(oldPath));

        AnimationClip other = new AnimationClip();
        AssetDatabase.CreateAsset(other, otherPath);
        AnimatorState otherState = stateMachine.AddState("Shared State");
        otherState.motion = other;
        EditorUtility.SetDirty(otherState);
        string otherGuid = AssetDatabase.AssetPathToGUID(otherPath);

        AnimationClip replacement = new AnimationClip();
        AssetDatabase.CreateAsset(replacement, newPath);
        string replacementGuid = AssetDatabase.AssetPathToGUID(newPath, AssetPathToGUIDOptions.OnlyExistingAssets);
        Assert.That(replacementGuid, Has.Length.EqualTo(32));
        Assert.That(replacementGuid, Is.Not.EqualTo(oldGuid));
        defaultState.motion = replacement;
        EditorUtility.SetDirty(defaultState);
        AssetDatabase.SaveAssets();
        Assert.That(ReimportControllerAndReadClipPath(controllerPath), Is.EqualTo(newPath));

        Assert.That(AssetDatabase.DeleteAsset(oldPath), Is.True);
        AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
        Assert.That(File.Exists(oldPath), Is.False);
        Assert.That(File.Exists($"{oldPath}.meta"), Is.False);
        Assert.That(AssetDatabase.AssetPathToGUID(oldPath, AssetPathToGUIDOptions.OnlyExistingAssets), Is.Empty);
        Assert.That(AssetDatabase.LoadAssetAtPath<AnimationClip>(oldPath), Is.Null);
        Assert.That(ReimportControllerAndReadClipPath(controllerPath), Is.EqualTo(newPath));
        Assert.That(AssetDatabase.GetDependencies(controllerPath), Does.Contain(otherPath).And.Not.Contain(oldPath));
        Assert.That(AssetDatabase.AssetPathToGUID(otherPath), Is.EqualTo(otherGuid));
    }

    private static byte[] EncodeColorPng(Color color)
    {
        Texture2D texture = new Texture2D(2, 2, TextureFormat.RGBA32, false);
        try
        {
            texture.SetPixels(new[] { color, color, color, color });
            texture.Apply();
            return texture.EncodeToPNG();
        }
        finally
        {
            Object.DestroyImmediate(texture);
        }
    }

    private static string ReimportControllerAndReadClipPath(string path)
    {
        AssetDatabase.ImportAsset(path, ReimportOptions);
        AnimatorController controller = AssetDatabase.LoadAssetAtPath<AnimatorController>(path);
        return AssetDatabase.GetAssetPath(controller.layers[0].stateMachine.defaultState.motion);
    }
}
