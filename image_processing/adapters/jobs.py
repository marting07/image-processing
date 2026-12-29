"""Tareas de lectura y cálculo que se ejecutan fuera del hilo gráfico."""

import numpy as np

from image_processing.adapters.patterns import generate_pattern
from image_processing.adapters.waves import waves
from image_processing.operations.color import compose_rgb, extract_channel, to_grayscale
from image_processing.operations.convolution import Kernel, apply_kernel
from image_processing.operations.histogram import Histogram, histogram
from image_processing.operations.neighborhood import filter_image
from image_processing.operations.point import (
    brightness, contrast, linear_range, negative, sigmoid, threshold,
)


_cancel = None


def initialize(cancel):
    global _cancel
    _cancel = cancel


def generate(kind: str, width: int, height: int) -> np.ndarray:
    if kind == "waves":
        return waves(width, height)
    return generate_pattern(kind, width, height)


def read_file(path: str) -> np.ndarray:
    from image_processing.adapters.images import read_image

    return read_image(path, cancelled=_cancel.is_set if _cancel is not None else None)


def convert(image: np.ndarray, mode: str) -> np.ndarray:
    if mode == "gray":
        return to_grayscale(image, cancelled=_cancel.is_set if _cancel is not None else None)
    if mode == "compare":
        return compose_rgb(*(extract_channel(image, channel) for channel in range(3)))
    return extract_channel(image, ("r", "g", "b").index(mode))


def transform(image: np.ndarray, operation: str, delta: int) -> np.ndarray:
    """Aplica la operación solicitada. El negativo y el cambio de rango ignoran el ajuste delta."""
    cancelled = _cancel.is_set if _cancel is not None else None
    if operation == "gray":
        return to_grayscale(image, cancelled=cancelled)
    if operation == "brightness":
        return brightness(image, delta, cancelled=cancelled)
    if operation == "negative":
        return negative(image, cancelled=cancelled)
    if operation == "contrast":
        return contrast(image, delta, cancelled=cancelled)
    if operation == "threshold":
        return threshold(image, delta, cancelled=cancelled)
    if operation == "sigmoid":
        return sigmoid(image, delta, cancelled=cancelled)
    if operation == "range":
        return linear_range(image, cancelled=cancelled)
    raise ValueError("Operación desconocida.")


def neighborhood(
    image: np.ndarray, kind: str, size: int, border: str, stride: int
) -> np.ndarray:
    """El paso espacia centros de salida, nunca los vecinos de cada centro."""
    return filter_image(
        image, kind, size, border, stride=stride,
        cancelled=_cancel.is_set if _cancel is not None else None,
    )


def kernel_filter(
    image: np.ndarray, kernel: Kernel, method: str, border: str, stride: int
) -> np.ndarray:
    return apply_kernel(
        image, kernel, method, border, stride=stride,
        cancelled=_cancel.is_set if _cancel is not None else None,
    )


def histograms(
    first: np.ndarray, second: np.ndarray | None
) -> tuple[Histogram, Histogram | None]:
    """Cuenta las intensidades de la entrada y del resultado cuando existe."""
    cancelled = _cancel.is_set if _cancel is not None else None
    source = histogram(first, cancelled=cancelled)
    result = histogram(second, cancelled=cancelled) if second is not None else None
    return source, result


def geometry(image, direct, interpolation, stride):
    """Solo se muestrean destinos. La entrada viaja a resolución completa."""
    from image_processing.operations.geometry import warp

    return warp(
        image, direct, interpolation, stride=stride,
        cancelled=_cancel.is_set if _cancel is not None else None,
    )


def fourier(region, channel, method, centered, logarithmic):
    from image_processing.lab.fourier import analyze

    return analyze(
        region, channel, method, centered, logarithmic,
        cancelled=_cancel.is_set if _cancel is not None else None,
    )


def fourier_views(coefficients, centered, logarithmic):
    from image_processing.operations.spectrum import spectrum_views

    return spectrum_views(
        coefficients, centered=centered, logarithmic=logarithmic,
        cancelled=_cancel.is_set if _cancel is not None else None,
    )


def filtering(plane, coefficients, method, spec):
    from image_processing.lab.filtering import filter_plane

    return filter_plane(
        plane, coefficients, method, spec,
        cancelled=_cancel.is_set if _cancel is not None else None,
    )


def _second_image(path, original_size):
    from image_processing.lab.pairs import region

    image = read_file(path)
    if image.shape[:2] != original_size:
        raise ValueError("Las dos imágenes deben tener el mismo ancho y alto.")
    return region(image)


def motion_pair(reference, original_size, truth, path):
    from image_processing.lab.registration import prepare

    moving = _second_image(path, original_size) if path else None
    return prepare(reference, truth=truth, moving=moving,
                   cancelled=_cancel.is_set if _cancel is not None else None)


def registration_fit(pair, method, iterations):
    from image_processing.lab.registration import estimate

    return estimate(pair, method, iterations, cancelled=_cancel.is_set if _cancel is not None else None)


def stereo_pair(image, original_size, path, scene, shift):
    from image_processing.lab.stereo import prepare

    right = _second_image(path, original_size) if path else None
    return prepare(image, right, scene, shift, cancelled=_cancel.is_set if _cancel is not None else None)


def stereo_match(pair, search):
    from image_processing.lab.stereo import analyze

    return analyze(pair, search, cancelled=_cancel.is_set if _cancel is not None else None)


def stereo_depth(disparity, focal, baseline):
    from image_processing.operations.depth import depth_map

    return depth_map(disparity, focal, baseline, cancelled=_cancel.is_set if _cancel is not None else None)


def geometry_study(mode, image, options):
    from image_processing.lab.mappings import compare_maps, fit_pairs, polar_pair

    analysis = {"mapping": compare_maps, "polar": polar_pair, "points": fit_pairs}[mode]
    return analysis(image, *options, cancelled=_cancel.is_set if _cancel is not None else None)


def spatial_study(image, scene, kind, radius, sigma, method, border):
    from image_processing.lab.spatial_study import study

    return study(image, scene, kind, radius, sigma, method, border,
                 cancelled=_cancel.is_set if _cancel is not None else None)


def integral_study(image, scene, rx, ry):
    from image_processing.lab.integral_study import study

    return study(image, scene, rx, ry, cancelled=_cancel.is_set if _cancel is not None else None)


def fourier_study(key, region, linear):
    """El padre limita la entrada real a 16 × 16 antes de transferirla."""
    from image_processing.lab.fourier_study import convolution, planes

    if linear is None:
        return planes(key, region, 0, 0)
    return convolution(key, region, 0, 0, linear=linear)


def sampling_comparison(region, factor, offset):
    from image_processing.lab.sampling_study import compare

    return compare(region, factor, offset, cancelled=_cancel.is_set if _cancel is not None else None)


def cosine_prepare(plane):
    from image_processing.operations.dct_compression import prepare

    return prepare(plane, cancelled=_cancel.is_set if _cancel is not None else None)


def cosine_render(prepared, percent, figure):
    from image_processing.lab.dct_study import render

    return render(prepared, percent, figure,
                  cancelled=_cancel.is_set if _cancel is not None else None)


def wavelet_study(source, levels, keep):
    from image_processing.lab.wavelet_study import study

    return study(source, levels, keep, cancelled=_cancel.is_set if _cancel is not None else None)


def orientation(analysis, method, topic, frequency, degrees, sigma):
    from image_processing.lab.orientation import study

    return study(analysis, method, topic, frequency, degrees, sigma,
                 cancelled=_cancel.is_set if _cancel is not None else None)


def prepare_restoration(plane, method, kind, size, sigma, seed):
    from image_processing.lab.restoration import prepare

    return prepare(plane, method, kind, size, sigma, seed,
                   cancelled=_cancel.is_set if _cancel is not None else None)


def restore_image(experiment, strength, regularizer):
    from image_processing.lab.restoration import restore

    return restore(experiment, strength, regularizer,
                   cancelled=_cancel.is_set if _cancel is not None else None)


def median_study(image, channel, size, probability, seed):
    from image_processing.lab.local_filters import median_study as study

    return study(image, channel, size, probability, seed,
                 cancelled=_cancel.is_set if _cancel is not None else None)


def binary_study(image, channel, size, level, operation, shape):
    from image_processing.lab.local_filters import binary_study as study

    return study(image, channel, size, level, operation, shape,
                 cancelled=_cancel.is_set if _cancel is not None else None)


def membrane(plane, spectrum, weight, method):
    from image_processing.lab.membrane import study

    return study(plane, spectrum, weight, method,
                 cancelled=_cancel.is_set if _cancel is not None else None)


def flow_frames(reference, original_size, motion, count, paths):
    """Simula desde la referencia, añade un segundo archivo o lee la secuencia completa."""
    from image_processing.adapters.sequence import read_frames
    from image_processing.lab.flow import consecutive, simulate

    cancelled = _cancel.is_set if _cancel is not None else None
    if not paths:
        return consecutive(simulate(reference, motion, count, cancelled=cancelled), motion)
    if len(paths) == 1:
        return (motion_pair(reference, original_size, None, paths[0]),)
    return consecutive(read_frames(paths, cancelled=cancelled))


def optical_flow(pair, options):
    from image_processing.lab.flow import analyze

    return analyze(pair, options, cancelled=_cancel.is_set if _cancel is not None else None)


def segmentation(image, channel, scene, noise, slope, level, dark, connectivity, minimum):
    from image_processing.lab.segmentation import study

    return study(image, channel, scene, noise, slope, level, dark, connectivity, minimum,
                 cancelled=_cancel.is_set if _cancel is not None else None)


def region_growing(plane, expected, working, size, seeds, criterion, tolerance, connectivity):
    from image_processing.lab.region_growing import study

    return study(plane, expected, working, size, seeds, criterion, tolerance, connectivity,
                 cancelled=_cancel.is_set if _cancel is not None else None)


def corner_field(image, channel, scene, noise, derivative, window):
    from image_processing.lab.corners import prepare

    return prepare(image, channel, scene, noise, derivative, window,
                   cancelled=_cancel.is_set if _cancel is not None else None)


def corner_points(field, method, k, fraction, radius, contrast):
    from image_processing.lab.corners import detect

    return detect(field, method, k, fraction, radius, contrast,
                  cancelled=_cancel.is_set if _cancel is not None else None)


def edge_field(image, channel, scene, noise, operator, sigma):
    from image_processing.lab.edges import prepare

    return prepare(image, channel, scene, noise, operator, sigma,
                   cancelled=_cancel.is_set if _cancel is not None else None)


def edge_points(field, high, ratio):
    from image_processing.lab.edges import detect

    return detect(field, high, ratio, cancelled=_cancel.is_set if _cancel is not None else None)


def line_field(image, channel, scene, noise, sigma, high, ratio, theta_step, rho_step, guided):
    from image_processing.lab.lines import prepare

    return prepare(image, channel, scene, noise, sigma, high, ratio, theta_step, rho_step, guided,
                   cancelled=_cancel.is_set if _cancel is not None else None)


def line_points(field, method, minimum, separation, gap, length):
    from image_processing.lab.lines import detect

    return detect(field, method, minimum, separation, gap, length,
                  cancelled=_cancel.is_set if _cancel is not None else None)


def circle_field(image, channel, scene, noise, sigma, high, ratio, first, last, guided):
    from image_processing.lab.circles import prepare

    return prepare(image, channel, scene, noise, sigma, high, ratio, first, last, guided,
                   cancelled=_cancel.is_set if _cancel is not None else None)


def circle_points(field, minimum, arc, separation):
    from image_processing.lab.circles import detect

    return detect(field, minimum, arc, separation,
                  cancelled=_cancel.is_set if _cancel is not None else None)


def regularization_field(image, channel, scene, noise, weight, periodic):
    from image_processing.lab.regularization import prepare

    return prepare(image, channel, scene, noise, weight, periodic,
                   cancelled=_cancel.is_set if _cancel is not None else None)


def regularization_runs(field, start, tolerance, limit):
    from image_processing.lab.regularization import detect

    return detect(field, start, tolerance, limit,
                  cancelled=_cancel.is_set if _cancel is not None else None)


def incomplete_field(image, channel, scene, noise, kind, fraction, weight):
    from image_processing.lab.incomplete import prepare

    return prepare(image, channel, scene, noise, kind, fraction, weight,
                   cancelled=_cancel.is_set if _cancel is not None else None)


def incomplete_runs(field, start, tolerance, limit):
    from image_processing.lab.incomplete import detect

    return detect(field, start, tolerance, limit,
                  cancelled=_cancel.is_set if _cancel is not None else None)


def edge_preserving_field(image, channel, scene, noise, weight):
    from image_processing.lab.edge_preserving import prepare

    return prepare(image, channel, scene, noise, weight,
                   cancelled=_cancel.is_set if _cancel is not None else None)


def edge_preserving_result(field, kind, scale, start, limit):
    from image_processing.lab.edge_preserving import detect

    return detect(field, kind, scale, start, limit,
                  cancelled=_cancel.is_set if _cancel is not None else None)


def reduce_photo(image, side):
    from image_processing.adapters.photos import reduce

    return reduce(image, side, cancelled=_cancel.is_set if _cancel is not None else None)


def _two_frames(paths, whole, cancelled):
    """Lee en gris los dos archivos, reducidos o en su recorte central."""
    from image_processing.adapters.photos import read_photos
    from image_processing.adapters.sequence import read_frames
    from image_processing.lab.fourier import center_region
    from image_processing.lab.horn_flow import SIDE

    if whole:
        return tuple(to_grayscale(photo, cancelled=cancelled)
                     for photo in read_photos(paths, SIDE, cancelled=cancelled))
    planes = read_frames(paths, cancelled=cancelled)
    height, width = planes[0].shape
    return tuple(center_region(p, (min(width, SIDE), min(height, SIDE))) for p in planes)


def horn_field(image, scene, paths, whole, noise, motion, passes):
    from image_processing.lab.horn_flow import prepare

    cancelled = _cancel.is_set if _cancel is not None else None
    frames = _two_frames(paths, whole, cancelled) if scene == "frames" else ()
    return prepare(image, scene, frames, noise, motion, passes, cancelled=cancelled)


def horn_flow(field, method, alpha, tolerance, limit):
    from image_processing.lab.horn_flow import detect

    return detect(field, method, alpha, tolerance, limit,
                  cancelled=_cancel.is_set if _cancel is not None else None)


def multiscale_field(image, scene, paths, whole, noise, motion):
    from image_processing.lab.multiscale_flow import prepare

    cancelled = _cancel.is_set if _cancel is not None else None
    frames = _two_frames(paths, whole, cancelled) if scene == "frames" else ()
    return prepare(image, scene, frames, noise, motion, cancelled=cancelled)


def multiscale_flow(field, alpha, levels, warps, passes, tolerance, limit):
    from image_processing.lab.multiscale_flow import detect

    return detect(field, alpha, levels, warps, passes, tolerance, limit,
                  cancelled=_cancel.is_set if _cancel is not None else None)


def parametric_field(image, scene, paths, whole, noise, motion):
    from image_processing.lab.parametric_registration import prepare

    cancelled = _cancel.is_set if _cancel is not None else None
    frames = _two_frames(paths, whole, cancelled) if scene == "frames" else ()
    return prepare(image, scene, frames, noise, motion, cancelled=cancelled)


def parametric_registration(field, levels, limit, start):
    from image_processing.lab.parametric_registration import detect

    return detect(field, levels, limit, start,
                  cancelled=_cancel.is_set if _cancel is not None else None)


def deformable_field(image, scene, paths, whole, noise, amplitude, cycles):
    from image_processing.lab.deformable_registration import prepare

    cancelled = _cancel.is_set if _cancel is not None else None
    frames = _two_frames(paths, whole, cancelled) if scene == "frames" else ()
    return prepare(image, scene, frames, noise, amplitude, cycles, cancelled=cancelled)


def deformable_registration(field, levels, limit, passes, alpha):
    from image_processing.lab.deformable_registration import detect

    return detect(field, levels, limit, passes, alpha,
                  cancelled=_cancel.is_set if _cancel is not None else None)


def panorama_field(image, scene, paths, side, *settings):
    from image_processing.adapters.photos import read_photos
    from image_processing.lab.panorama import prepare

    cancelled = _cancel.is_set if _cancel is not None else None
    photos = read_photos(paths, side, cancelled=cancelled) if scene == "frames" else ()
    return prepare(image, scene, photos, *settings, cancelled=cancelled)


def panorama(field, passes):
    from image_processing.lab.panorama import detect

    return detect(field, passes, cancelled=_cancel.is_set if _cancel is not None else None)


def histogram_class_field(image, channel, scene, noise, spread):
    from image_processing.lab.histogram_classes import prepare

    return prepare(image, channel, scene, noise, spread,
                   cancelled=_cancel.is_set if _cancel is not None else None)


def histogram_classes(field, size, limit):
    from image_processing.lab.histogram_classes import detect

    return detect(field, size, limit, cancelled=_cancel.is_set if _cancel is not None else None)


def graph_cut(field, size, source, weight, contrast, connectivity):
    from image_processing.lab.graph_cut import detect

    return detect(field, size, source, weight, contrast, connectivity,
                  cancelled=_cancel.is_set if _cancel is not None else None)


def shape_field(image, channel, scene, noise, turn, growth):
    from image_processing.lab.shape_recognition import prepare

    return prepare(image, channel, scene, noise, turn, growth,
                   cancelled=_cancel.is_set if _cancel is not None else None)


def shape_recognition(field, bases, within):
    from image_processing.lab.shape_recognition import detect

    return detect(field, bases, within,
                  cancelled=_cancel.is_set if _cancel is not None else None)


def unknown_field(image, channel, scene, noise, turn, growth):
    from image_processing.lab.unknown_shapes import prepare

    return prepare(image, channel, scene, noise, turn, growth,
                   cancelled=_cancel.is_set if _cancel is not None else None)


def unknown_shapes(field, measures, count, lost):
    from image_processing.lab.unknown_shapes import detect

    return detect(field, measures, count, lost,
                  cancelled=_cancel.is_set if _cancel is not None else None)


def digit_field(image, channel, scene, shift):
    from image_processing.adapters.digits import read_digits
    from image_processing.lab.digit_recognition import prepare

    return prepare(*read_digits(), image, channel, scene, shift,
                   cancelled=_cancel.is_set if _cancel is not None else None)


def digit_recognition(field, size):
    from image_processing.lab.digit_recognition import detect

    return detect(field, size, cancelled=_cancel.is_set if _cancel is not None else None)


def digit_network(field, settings, trained):
    from image_processing.lab.digit_network import detect

    return detect(field, settings, trained,
                  cancelled=_cancel.is_set if _cancel is not None else None)


def digit_convolution(field, settings, trained):
    from image_processing.lab.digit_convolution import detect

    return detect(field, settings, trained,
                  cancelled=_cancel.is_set if _cancel is not None else None)


def face_field(light, noise):
    from image_processing.lab.face_verification import prepare

    return prepare(light, noise, cancelled=_cancel.is_set if _cancel is not None else None)


def face_verification(field, error, tone, passes, admitted):
    from image_processing.lab.face_verification import detect

    return detect(field, error, tone, passes, admitted,
                  cancelled=_cancel.is_set if _cancel is not None else None)


def face_photos_field(folder, count):
    from image_processing.adapters.muct import read_people
    from image_processing.lab.face_photos import arrange

    return arrange(read_people(folder, count,
                               cancelled=_cancel.is_set if _cancel is not None else None))


def face_photos(field, error, shift, tone, passes, admitted):
    from image_processing.lab.face_photos import detect

    return detect(field, error, shift, tone, passes, admitted,
                  cancelled=_cancel.is_set if _cancel is not None else None)


def face_network_field(folder, count):
    """folder vacío pide los dibujos. Las fotos ya tienen los puntos marcados a mano."""
    from image_processing.adapters.muct import read_people
    from image_processing.lab.face_network import ERROR, draw, prepare

    cancelled = _cancel.is_set if _cancel is not None else None
    if folder:
        return prepare(read_people(folder, count, cancelled=cancelled), 0, cancelled=cancelled)
    return prepare(draw(count, cancelled=cancelled), ERROR, cancelled=cancelled)


def face_network(field, settings, admitted, trained):
    from image_processing.lab.face_network import detect

    return detect(field, settings, admitted, trained,
                  cancelled=_cancel.is_set if _cancel is not None else None)


def gallery_field(light, noise, error, previous):
    from image_processing.lab.face_identification import prepare

    return prepare(light, noise, error, previous,
                   cancelled=_cancel.is_set if _cancel is not None else None)


def face_identification(field, enrolled, shots, size, admitted):
    from image_processing.lab.face_identification import detect

    return detect(field, enrolled, shots, size, admitted,
                  cancelled=_cancel.is_set if _cancel is not None else None)


def region_merging_field(image, channel, scene, noise, spread, size):
    from image_processing.lab.region_merging import prepare

    return prepare(image, channel, scene, noise, spread, size,
                   cancelled=_cancel.is_set if _cancel is not None else None)


def region_merging(field, strength, scale, minimum):
    from image_processing.lab.region_merging import detect

    return detect(field, strength, scale, minimum,
                  cancelled=_cancel.is_set if _cancel is not None else None)
