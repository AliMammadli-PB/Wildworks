using UnrealBuildTool;

public class Wildworks : ModuleRules
{
	public Wildworks(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "PhysicsCore", "InputCore", "EnhancedInput", "NetCore", "Slate", "SlateCore", "HTTP", "Json", "RHI", "RenderCore", "UMG", "MoviePlayer", "AnimationCore", "AudioMixer", "GeometryCore", "GeometryFramework", "Landscape", "MediaAssets", "Sockets", "Networking", "ApplicationCore", "WebSockets", "Voice" });
		if (Target.bBuildEditor) PrivateDependencyModuleNames.AddRange(new[] { "ChaosClothAssetEngine", "Foliage", "MeshDescription", "StaticMeshDescription" }); // GenesisSession::ExportOutfit, MakeLandscape and the stream, editor only
	}
}
