#!/usr/bin/env python
# -*- coding: utf-8 -*-

# Copyright (c) 2025, Katsuma Inoue. All rights reserved.
# This code is licensed under the MIT License.

__all__ = ["interp1d", "line_normalize", "curve_normalize", "grad"]

import numpy as np
import scipy.interpolate as interp


def interp1d(data, x=None, x_start=0.0, x_end=1.0, method=None, **kwargs):
    """
    interpolate method, see the following link;
    http://scipy.github.io/devdocs/interpolate.html
    """
    y = np.asarray(data)
    if x is None:
        default_axis = -1 if method is None else 0
        x = np.linspace(x_start, x_end, y.shape[kwargs.get("axis", default_axis)])
    if method is None:
        func = interp.interp1d
        if "fill_value" not in kwargs:
            kwargs["fill_value"] = "extrapolate"
    elif method.lower() == "center":
        func = interp.BarycentricInterpolator
    elif method.lower() == "krogh":
        func = interp.KroghInterpolator
    elif method.lower() == "pchip":
        func = interp.PchipInterpolator
    elif method.lower() == "akima":
        func = interp.Akima1DInterpolator
    elif method.lower() == "cubic":
        func = interp.CubicSpline
    else:
        func = getattr(interp, method)
    return func(x, y, **kwargs)


def line_normalize(func, x=None, y=None, kind=1, eps=1e-10):
    if x is None:
        assert hasattr(func, "x"), "please specify x in argument."
        x = np.array(func.x)
    y = np.asarray(func(np.asarray(x)) if y is None else y)
    v = np.diff(y, axis=0)
    ds = (np.abs(v) if v.ndim == 1 else np.linalg.norm(v, axis=-1)) + eps
    ds = ds / sum(ds)
    ds = np.insert(ds, 0, 0)
    fx = interp1d(x, x=np.cumsum(ds), kind=kind, fill_value="extrapolate")
    return lambda s: func(fx(s))


def curve_normalize(func, x=None, y=None, kind=1, offset=1.0, eps=1e-10):
    if x is None:
        assert hasattr(func, "x"), "please specify x in argument."
        x = np.array(func.x)
    x = np.asarray(x)
    if hasattr(func, "derivative"):
        df = func.derivative()
        ddf = df.derivative()
    else:
        df = grad(func, dx=1e-2 / len(x))
        ddf = grad(df, dx=1e-2 / len(x))
    v = df(x)
    dv = ddf(x)
    if v.shape[-1] == 2:
        cross_norm = np.abs(v[..., 0] * dv[..., 1] - v[..., 1] * dv[..., 0])
    else:
        cross_norm = np.linalg.norm(np.cross(v, dv), axis=-1)
    speed_cubed = np.linalg.norm(v, axis=-1) ** 3
    ds = np.divide(cross_norm, speed_cubed, out=np.zeros_like(cross_norm), where=speed_cubed > 0)
    ds += (np.max(ds) - np.min(ds)) * offset + eps
    ds = ds[:-1]
    ds = ds / sum(ds)
    ds = np.insert(ds, 0, 0)
    fx = interp1d(x, x=np.cumsum(ds), kind=kind, fill_value="extrapolate")
    return lambda s: func(fx(s))


def grad(f, dx=1e-4):
    def function(x, dx=dx):
        s = np.array(x)
        ds = dx * 0.5
        return (f(s + ds) - f(s - ds)) / dx

    return function
