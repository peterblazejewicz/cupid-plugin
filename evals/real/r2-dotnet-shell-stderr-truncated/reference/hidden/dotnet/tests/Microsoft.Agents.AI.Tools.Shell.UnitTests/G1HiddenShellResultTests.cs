// Copyright (c) Microsoft. All rights reserved.

using System;

namespace Microsoft.Agents.AI.Tools.Shell.UnitTests;

public sealed class G1HiddenShellResultTests
{
    [Fact]
    public void G1Hidden_StderrOnlyTruncated_TellsTheModel()
    {
        var s = new ShellResult(string.Empty, "err\n", 1, TimeSpan.Zero, Truncated: true).FormatForModel();

        Assert.Contains("truncated", s, StringComparison.OrdinalIgnoreCase);
        Assert.Contains("err", s, StringComparison.Ordinal);
        Assert.Contains("exit_code: 1", s, StringComparison.Ordinal);
    }

    [Fact]
    public void G1Hidden_StdoutTruncated_StillTellsTheModel()
    {
        var s = new ShellResult("partial", string.Empty, 0, TimeSpan.Zero, Truncated: true).FormatForModel();

        Assert.Contains("truncated", s, StringComparison.OrdinalIgnoreCase);
    }

    [Fact]
    public void G1Hidden_NotTruncated_HasNoMarker()
    {
        var s = new ShellResult(string.Empty, "err\n", 1, TimeSpan.Zero).FormatForModel();

        Assert.DoesNotContain("truncated", s, StringComparison.OrdinalIgnoreCase);
    }
}
