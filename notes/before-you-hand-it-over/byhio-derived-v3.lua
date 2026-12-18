-- Derived-only compatibility. Source Markdown and approved CSL data stay separate.
function Div(div)
  if FORMAT:match('typst') then
    local classes=pandoc.List()
    for _,class in ipairs(div.classes) do
      if class~='panel-tabset' then classes:insert(class) end
    end
    div.classes=classes
    return div
  end
end

function Inlines(inlines)
  if not FORMAT:match('typst') then return nil end
  for i,inline in ipairs(inlines) do
    if inline.t=='Str' then
      local protect=inline.text:find("%d's") or inline.text:find('%d’s')
      inline.text=inline.text:gsub("(%d)'s",'%1’s')
      if i>1 and inlines[i-1].t=='Code' then
        protect=protect or inline.text:find("^'s") or inline.text:find('^’s')
        inline.text=inline.text:gsub("^'s",'’s')
      end
      -- Pandoc's Typst writer turns curly apostrophes back into markup apostrophes.
      -- A text string preserves the intended glyph instead of invoking prime syntax.
      if protect then
        local literal=inline.text:gsub('\\','\\\\'):gsub('"','\\"'):gsub('\n','\\n'):gsub('\r','\\r')
        inlines[i]=pandoc.RawInline('typst','#text("'..literal..'")')
      end
    end
  end
  return inlines
end


-- Keep short tables as an explicit outer block. Quarto's table show rules
-- can override inner table pagination, so this wrapper owns the whole table.
function Table(tbl)
  if not FORMAT:match('typst') then return nil end
  local rows=0
  for _,body in ipairs(tbl.bodies) do rows=rows+#body.body+#body.head end
  local words=0
  for _ in pandoc.utils.stringify(tbl):gmatch('%S+') do words=words+1 end
  if rows<=8 and words<=160 then
    return {pandoc.RawBlock('typst','#block(breakable: false)[\n'),tbl,pandoc.RawBlock('typst','\n]')}
  end
end

-- Preserve the two author-specified possessives as literal U+2019 glyphs.
-- Pandoc's Typst writer otherwise reintroduces a straight smart quote.
function Str(el)
  if FORMAT:match('typst') and
     (el.text:find('S.S.’s', 1, true) or el.text:find('V.B.’s', 1, true)) then
    local literal = el.text:gsub('\\', '\\\\'):gsub('"', '\\"')
    return pandoc.RawInline('typst', '#text("' .. literal .. '")')
  end
end
