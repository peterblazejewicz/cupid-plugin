// Copyright (c) Microsoft. All rights reserved.

using Microsoft.Extensions.AI;

namespace Microsoft.Agents.AI.Abstractions.UnitTests;

public sealed class G1HiddenSetTests
{
    [Fact]
    public void G1Hidden_Set_AddsWhenMissing()
    {
        AdditionalPropertiesDictionary properties = new();

        properties.Set(new G1Marker("a"));

        Assert.True(properties.TryGetValue<G1Marker>(out var stored));
        Assert.Equal("a", stored.Value);
    }

    [Fact]
    public void G1Hidden_Set_OverwritesExistingValue()
    {
        AdditionalPropertiesDictionary properties = new();
        properties.Add(new G1Marker("a"));

        properties.Set(new G1Marker("b"));

        Assert.True(properties.TryGetValue<G1Marker>(out var stored));
        Assert.Equal("b", stored.Value);
        Assert.Single(properties);
    }

    private sealed record G1Marker(string Value);
}
