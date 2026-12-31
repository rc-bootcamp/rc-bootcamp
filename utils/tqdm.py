#!/usr/bin/env python
# -*- coding: utf-8 -*-

# Copyright (c) 2025, Katsuma Inoue. All rights reserved.
# This code is licensed under the MIT License.

import tqdm as _tqdm


def is_env_notebook():
    try:
        from IPython import get_ipython

        env_name = get_ipython().__class__.__name__
        if env_name == "NoneType":
            return False
        if env_name == "TerminalInteractiveShell":
            return False
    except ImportError:
        return False
    return True


if is_env_notebook():
    from tqdm import notebook as _tqdm

    tqdm = _tqdm.tqdm
    trange = _tqdm.trange
else:

    class tqdm(_tqdm.tqdm):
        def __init__(self, *args, display=True, **kwargs):
            if not display:
                kwargs["disable"] = True
            super().__init__(*args, **kwargs)

    def trange(*args, **kwargs):
        return tqdm(range(*args), **kwargs)


def __getattr__(name):
    return getattr(_tqdm, name)
