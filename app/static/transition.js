// The board slides only when another folder opens, not when filters change.
addEventListener("pagereveal", (event) => {
  const from = window.navigation?.activation?.from?.url;
  if (!event.viewTransition || !from) return;
  const place = (address) => {
    const url = new URL(address, location.href);
    return url.pathname + "?" + (url.searchParams.get("folder") || "");
  };
  if (place(from) === place(location.href)) event.viewTransition.skipTransition();
});
