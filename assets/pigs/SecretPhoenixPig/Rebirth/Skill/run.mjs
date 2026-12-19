import {readFileSync} from "node:fs"
import {pathToFileURL} from "node:url"
const {LuauState} = await import(process.argv[2] ? pathToFileURL(process.argv[2]).href : "luau-web")
const read = name => readFileSync(new URL(name, import.meta.url), "utf8").replace(/^\uFEFF/, "")
const state = await LuauState.createAsync({print:console.log})
try {
    const code = "local Rebirth = (function()\n" + read("PhoenixRebirth.lua") + "\nend)()\n" + read("Tests.luau")
    const result = await state.loadstring(code,"PhoenixRebirthTests",true)()
    if (result[0] !== true) throw new Error("Test suite did not finish")
} finally {
    state.destroy()
}
