-- Demonstration only: marker headers are not authenticated identities.
function envoy_on_request(handle)
  handle:headers():replace("x-netlab-request", "lua-v1")
  local path = handle:headers():get(":path") or ""
  local path_only = string.match(path, "^[^?]*")
  if path_only == "/blocked" then
    handle:respond(
      {
        [":status"] = "403",
        ["content-type"] = "text/plain; charset=utf-8",
        ["x-netlab-response"] = "lua-local-reply"
      },
      "blocked by Lua demo\n"
    )
    return
  end
end

function envoy_on_response(handle)
  handle:headers():replace("x-netlab-response", "lua-v1")
end
