using UnrealBuildTool;

public class Wildworks : ModuleRules
{
	public Wildworks(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "InputCore", "EnhancedInput", "NetCore", "Slate", "SlateCore", "HTTP", "Json", "RHI", "RenderCore", "UMG", "MoviePlayer", "AnimationCore", "GeometryCore", "GeometryFramework" });
		if (Target.bBuildEditor) PrivateDependencyModuleNames.AddRange(new[] { "ChaosClothAssetEngine", "Landscape" }); // GenesisSession::ExportOutfit and MakeLandscape, editor only
	}
}
