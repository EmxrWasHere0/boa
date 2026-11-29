def on_load(ctx):
    print('[PLUGIN] Loaded')
def on_enable(ctx):
    ctx.listen('demo.ping', lambda event: print('[PLUGIN] Ping'))
    print('[PLUGIN] Enabled')
def on_disable(ctx):
    print('[PLUGIN] Disabled')
def on_unload(ctx):
    print('[PLUGIN] Unloaded')
