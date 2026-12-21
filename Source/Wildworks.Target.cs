using UnrealBuildTool;

public class WildworksTarget : TargetRules
{
	public WildworksTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Game;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.AddRange(new[] { "Wildworks", "ElectricDreamsSample" }); // the second is Epic's sample module, see Tools/link_electric_dreams.ps1
	}
}
