using UnrealBuildTool;

public class Wildworks : ModuleRules
{
	public Wildworks(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "InputCore", "EnhancedInput", "NetCore", "Slate", "SlateCore", "HTTP", "Json", "RHI", "RenderCore", "UMG", "MoviePlayer", "AnimationCore" });
	}
}
