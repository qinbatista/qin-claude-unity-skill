using System;
using System.IO;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

public class UnityTaskWorkspaceCases
{
    [Test]
    public void ImportsTaggedImageAndSourceInsideTaskCache()
    {
        string run = Environment.GetEnvironmentVariable("UNITY_TASK_RUN");
        string tag = Environment.GetEnvironmentVariable("UNITY_TEST_ASSET_TAG");
        Assert.That(run, Is.Not.Null.And.Not.Empty);
        Assert.That(tag, Does.StartWith("UnityTest_"));
        Assert.That(Path.GetFullPath(Application.dataPath), Is.EqualTo(Path.Combine(run, "receiver", "Assets")));

        string folder = "Assets/" + tag;
        string image = folder + "/Probe.png";
        string script = folder + "/Editor/UnityTaskWorkspaceCases.cs";
        Assert.That(AssetDatabase.LoadAssetAtPath<Texture2D>(image).width, Is.GreaterThan(0));
        Assert.That(AssetDatabase.LoadAssetAtPath<MonoScript>(script), Is.Not.Null);
        foreach (string asset in new[] { folder, image, script })
        {
            Assert.That(File.Exists(asset + ".meta"), Is.True, asset);
            Assert.That(AssetDatabase.AssetPathToGUID(asset), Has.Length.EqualTo(32), asset);
        }
    }
}
