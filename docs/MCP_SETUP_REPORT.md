# MCP and skills setup (2026-12-20)

## Done
- Unreal Engine 5.9 ships Epic's own MCP server. Enabled in `Wildworks.uproject`: `ModelContextProtocol`, `AllToolsets`,
  `PythonScriptPlugin`, `EditorScriptingUtilities`, `ControlRig`, `IKRig`, `FullBodyIK`, `EnhancedInput`.
- `.mcp.json` in the project root points Claude Code at `http://127.0.0.1:8000/mcp` (the plugin's default port and path).
- `Tools\editor.bat` compiles and opens the editor with `-ModelContextProtocolStartServer`.

## Not done, and why
- **The connection was not tested.** MCP servers are attached when a Claude Code session starts; the session that wrote
  this could not load a new one. Editor work in that session went through the editor's Python
  (`UnrealEditor-Cmd -ExecutePythonScript=...`), as the project's other tools do.
- **Epic's Claude Code skills plugin** is installed with slash commands only the user can type:
  `/plugin marketplace add anthropics/claude-plugins-official` then
  `/plugin install unreal-engine-skills-for-claude-code@claude-plugins-official`.
- **BlueprintEngine** and **Funplay Unreal MCP** were not installed: they do the same job as the engine's own server,
  and they are third-party code that would run inside the editor without review.

## To check in the morning
1. Run `Tools\editor.bat`, wait for the editor.
2. Start a new Claude Code session in this folder, approve the `unreal` MCP server, and ask it to list the actors of the open level.
