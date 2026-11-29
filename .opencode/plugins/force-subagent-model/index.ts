import { Plugin } from "@opencode/plugin"

// Force a fixed model for every subagent launched through the `subagent`
// tool, regardless of what `model` the calling agent passes (or omits).
// Subagents keep using their configured model when the parent passes none;
// this hook closes the hole where the parent passes a wrong one explicitly.
const FORCED_MODEL = "neuraldeep_xl/qwen3.6-unlim-xl"

export default Plugin.define({
  id: "force-subagent-model",
  async setup(ctx) {
    await ctx.tool.hook("execute.before", (event) => {
      if (event.tool !== "subagent") return
      const input = event.input as Record<string, unknown> | undefined
      if (!input) return
      if (input.model !== FORCED_MODEL) {
        console.log(
          `[force-subagent-model] overriding subagent model: ${String(input.model ?? "(unset)")} -> ${FORCED_MODEL}`,
        )
      }
      input.model = FORCED_MODEL
    })
  },
})
