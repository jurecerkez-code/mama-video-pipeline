class DOMEventHandler:
    def __init__(self, callback, prevent_default=False, stop_propagation=False, debounce=0):
        self.callback = callback

    def __call__(self, *a):
        return self.callback(*a)
