--!strict
-- [ChatStyler 2026-12-17] Colorful Roblox TextChatService styling + Player Role & Custom Tags
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TextChatService = game:GetService("TextChatService")

local TagTemplates = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config"):WaitForChild("TagTemplates"))

local ChatStyler = {}
local started = false

local NAME_PALETTE = {
	"#FF8FAB", -- Sakura Pink
	"#7CE8FF", -- Sky Cyan
	"#FFE066", -- Sunny Gold
	"#9BF6A8", -- Mint Green
	"#C8A8FF", -- Lavender
	"#FFB36B", -- Peach Orange
	"#6EE7B7", -- Emerald Mint
	"#FDE68A", -- Cream Yellow
}

local escapeRich = TagTemplates.EscapeRich
local formatTagRich = TagTemplates.FormatTagRich

local function getRoleInfo(p: Player): (string, string, string)
	local custom = p:GetAttribute("CustomTag")
	if type(custom) == "string" and custom ~= "" then
		local st = tostring(p:GetAttribute("CustomTagStyle") or "Normal")
		local col = tostring(p:GetAttribute("CustomTagColor") or "#FFD24C")
		if custom == "Beta Tester" then custom = "Beta Test" end
		return custom, st, col
	end
	local tag = p:GetAttribute("PlayerRoleTag")
	if tag == "Dev" or (tag == nil and p:GetAttribute("IsGameAdmin") == true) then
		return "Dev", "Gold", "#FFD24C"
	end
	if tag == "Beta Test" or tag == "Beta Tester" or (tag == nil and p:GetAttribute("IsBetaTester") == true) then
		return "Beta Test", "Neon", "#6EE2FF"
	end
	if type(tag) == "string" and tag ~= "" then
		return tag, "Normal", "#A8EEB2"
	end
	return "", "Normal", "#FFFFFF"
end

local function pickNameColor(p: Player, style: string, tagHex: string, hasTag: boolean): string
	if hasTag then
		local def = TagTemplates.ById[style]
		if def and def.Palette and def.Palette[1] then
			return def.Palette[1]
		end
		if tagHex:match("^#%x%x%x%x%x%x$") then
			return tagHex
		end
	end
	local idx = (math.abs(p.UserId) % #NAME_PALETTE) + 1
	return NAME_PALETTE[idx]
end

function ChatStyler.Start()
	if started then return end
	started = true

	local cw = TextChatService:FindFirstChildOfClass("ChatWindowConfiguration")
	if cw then
		cw.TextSize = 22
		cw.WidthScale = 1.15
		cw.HeightScale = 1.1
		cw.BackgroundColor3 = Color3.fromRGB(24, 20, 32)
		cw.BackgroundTransparency = 0.25
		cw.TextColor3 = Color3.fromRGB(255, 252, 245)
	end
	local ci = TextChatService:FindFirstChildOfClass("ChatInputBarConfiguration")
	if ci then
		ci.TextSize = 20
	end
	local bc = TextChatService:FindFirstChildOfClass("BubbleChatConfiguration")
	if bc then
		bc.TextSize = 20
	end

	TextChatService.OnIncomingMessage = function(message: TextChatMessage)
		local winCfg = TextChatService:FindFirstChildOfClass("ChatWindowConfiguration")
		if not winCfg then
			return nil
		end
		local props = winCfg:DeriveNewMessageProperties()
		if message.TextSource then
			local plr = Players:GetPlayerByUserId(message.TextSource.UserId)
			if plr then
				local tagText, style, hexCol = getRoleInfo(plr)
				local safeName = escapeRich(plr.DisplayName or plr.Name)
				local nameHex = pickNameColor(plr, style, hexCol, tagText ~= "")
				local nameRich = string.format('<font color="%s"><b>%s</b></font>:', nameHex, safeName)
				if tagText ~= "" then
					props.PrefixText = formatTagRich(tagText, style, hexCol) .. " " .. nameRich
				else
					props.PrefixText = nameRich
				end
				props.TextColor3 = Color3.fromRGB(255, 252, 245)
			end
		else
			props.TextColor3 = Color3.fromRGB(255, 224, 118)
		end
		return props
	end
end

return ChatStyler
