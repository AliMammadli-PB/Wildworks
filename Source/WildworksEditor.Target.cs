using UnrealBuildTool;

public class WildworksEditorTarget : TargetRules
{
	public WildworksEditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.AddRange(new[] { "Wildworks", "ElectricDreamsSample" }); // the second is Epic's sample module, see Tools/link_electric_dreams.ps1
	}
}
