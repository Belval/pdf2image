import os
import sys
import errno
import pathlib
import tempfile
import unittest
import time
import shutil
import subprocess
import tracemalloc
from inspect import signature
from io import BytesIO
from multiprocessing.dummy import Pool
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from PIL import Image, PngImagePlugin

from pdf2image.pdf2image import _get_poppler_version
from pdf2image import (
    convert_from_bytes,
    convert_from_path,
    parsers,
    pdfinfo_from_bytes,
    pdfinfo_from_path,
)
from pdf2image.exceptions import (
    PDFInfoNotInstalledError,
    PDFPageCountError,
    PDFSyntaxError,
    PDFPopplerTimeoutError,
)

from functools import wraps

PROFILE_MEMORY = os.environ.get("PROFILE_MEMORY", False)
if PROFILE_MEMORY:
    from memory_profiler import profile as profile_memory

try:
    subprocess.call(
        ["pdfinfo", "-h"], stdout=open(os.devnull, "w"), stderr=open(os.devnull, "w")
    )
    POPPLER_INSTALLED = True
except OSError as e:
    if e.errno == errno.ENOENT:
        POPPLER_INSTALLED = False


def profile(f):
    if PROFILE_MEMORY:

        @wraps(f)
        @profile_memory
        def wrapped(*args, **kwargs):
            r = f(*args, **kwargs)
            return r

        return wrapped
    else:

        @wraps(f)
        def wrapped(*args, **kwargs):
            r = f(*args, **kwargs)
            return r

        return wrapped


def get_poppler_path():
    return pathlib.Path(shutil.which("pdftoppm")).parent


class PDFConversionMethods(unittest.TestCase):
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_hyphen_prefixed_pdf_paths(self):
        source = os.path.abspath("./tests/test.pdf")
        cwd = os.getcwd()
        with TemporaryDirectory() as directory:
            shutil.copyfile(source, os.path.join(directory, "-v"))
            try:
                os.chdir(directory)
                for path in ("-v", "./-v", pathlib.Path("-v")):
                    with self.subTest(path=path, operation="pdfinfo"):
                        self.assertEqual(pdfinfo_from_path(path)["Pages"], 1)
                    for use_pdftocairo in (False, True):
                        with self.subTest(path=path, use_pdftocairo=use_pdftocairo):
                            images = convert_from_path(
                                path, dpi=30, use_pdftocairo=use_pdftocairo
                            )
                            try:
                                self.assertEqual(len(images), 1)
                                self.assertGreater(images[0].width, 0)
                            finally:
                                for image in images:
                                    image.close()
            finally:
                os.chdir(cwd)

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_bytes(self):
        start_time = time.time()
        with open("./tests/test.pdf", "rb") as pdf_file:
            images_from_bytes = convert_from_bytes(pdf_file.read())
            self.assertTrue(len(images_from_bytes) == 1)
        print("test_conversion_from_bytes: {} sec".format(time.time() - start_time))

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_path(self):
        start_time = time.time()
        images_from_path = convert_from_path("./tests/test.pdf")
        self.assertTrue(len(images_from_path) == 1)
        print("test_conversion_from_path: {} sec".format(time.time() - start_time))

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_bytes_using_dir(self):
        start_time = time.time()
        with TemporaryDirectory() as path:
            with open("./tests/test.pdf", "rb") as pdf_file:
                images_from_bytes = convert_from_bytes(
                    pdf_file.read(), output_folder=path
                )
                self.assertTrue(len(images_from_bytes) == 1)
                [im.close() for im in images_from_bytes]
        print(
            "test_conversion_from_bytes_using_dir: {} sec".format(
                time.time() - start_time
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_path_using_dir(self):
        start_time = time.time()
        with TemporaryDirectory() as path:
            images_from_path = convert_from_path("./tests/test.pdf", output_folder=path)
            self.assertTrue(len(images_from_path) == 1)
            [im.close() for im in images_from_path]
        print(
            "test_conversion_from_path_using_dir: {} sec".format(
                time.time() - start_time
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_bytes_14(self):
        start_time = time.time()
        with open("./tests/test_14.pdf", "rb") as pdf_file:
            images_from_bytes = convert_from_bytes(pdf_file.read())
            self.assertTrue(len(images_from_bytes) == 14)
        print(
            "test_conversion_from_bytes_14: {} sec".format(
                (time.time() - start_time) / 14.0
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_path_14(self):
        start_time = time.time()
        images_from_path = convert_from_path("./tests/test_14.pdf")
        self.assertTrue(len(images_from_path) == 14)
        print(
            "test_conversion_from_path_14: {} sec".format(
                (time.time() - start_time) / 14.0
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_bytes_using_dir_14(self):
        start_time = time.time()
        with TemporaryDirectory() as path:
            with open("./tests/test_14.pdf", "rb") as pdf_file:
                images_from_bytes = convert_from_bytes(
                    pdf_file.read(), output_folder=path
                )
                self.assertTrue(len(images_from_bytes) == 14)
                [im.close() for im in images_from_bytes]
        print(
            "test_conversion_from_bytes_using_dir_14: {} sec".format(
                (time.time() - start_time) / 14.0
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_path_using_dir_14(self):
        start_time = time.time()
        with TemporaryDirectory() as path:
            images_from_path = convert_from_path(
                "./tests/test_14.pdf", output_folder=path
            )
            self.assertTrue(len(images_from_path) == 14)
            [im.close() for im in images_from_path]
        print(
            "test_conversion_from_path_using_dir_14: {} sec".format(
                (time.time() - start_time) / 14.0
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    @unittest.skipIf(
        os.environ.get("CI") == "true",
        "Skipping this test on CI.",
    )
    def test_conversion_from_bytes_241(self):  # pragma: no cover
        start_time = time.time()
        with open("./tests/test_241.pdf", "rb") as pdf_file:
            images_from_bytes = convert_from_bytes(pdf_file.read())
            self.assertTrue(len(images_from_bytes) == 241)
        print(
            "test_conversion_from_bytes_241: {} sec".format(
                (time.time() - start_time) / 241.0
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    @unittest.skipIf(
        os.environ.get("CI") == "true",
        "Skipping this test on CI.",
    )
    def test_conversion_from_path_241(self):  # pragma: no cover
        start_time = time.time()
        images_from_path = convert_from_path("./tests/test_241.pdf")
        self.assertTrue(len(images_from_path) == 241)
        print(
            "test_conversion_from_path_241: {} sec".format(
                (time.time() - start_time) / 241.0
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    @unittest.skipIf(
        os.environ.get("CI") == "true",
        "Skipping this test on CI.",
    )
    def test_conversion_from_bytes_using_dir_241(self):  # pragma: no cover
        start_time = time.time()
        with TemporaryDirectory() as path:
            with open("./tests/test_241.pdf", "rb") as pdf_file:
                images_from_bytes = convert_from_bytes(
                    pdf_file.read(), output_folder=path
                )
                self.assertTrue(len(images_from_bytes) == 241)
                [im.close() for im in images_from_bytes]
        print(
            "test_conversion_from_bytes_using_dir_241: {} sec".format(
                (time.time() - start_time) / 241.0
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    @unittest.skipIf(
        os.environ.get("CI") == "true",
        "Skipping this test on CI.",
    )
    def test_conversion_from_path_using_dir_241(self):  # pragma: no cover
        start_time = time.time()
        with TemporaryDirectory() as path:
            images_from_path = convert_from_path(
                "./tests/test_241.pdf", output_folder=path
            )
            self.assertTrue(len(images_from_path) == 241)
            [im.close() for im in images_from_path]
        print(
            "test_conversion_from_path_using_dir_241: {} sec".format(
                (time.time() - start_time) / 241.0
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_empty_if_not_pdf(self):
        start_time = time.time()
        with self.assertRaises(Exception):
            convert_from_path("./tests/test.jpg")
        print("test_empty_if_not_pdf: {} sec".format(time.time() - start_time))

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_empty_if_file_not_found(self):
        start_time = time.time()
        with self.assertRaises(Exception):
            convert_from_path("./tests/totally_a_real_file_in_folder.xyz")
        print("test_empty_if_file_not_found: {} sec".format(time.time() - start_time))

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_empty_if_corrupted_pdf(self):
        start_time = time.time()
        with self.assertRaises(Exception):
            convert_from_path("./tests/test_corrupted.pdf")
        print("test_empty_if_corrupted_pdf: {} sec".format(time.time() - start_time))

    ## Test first page

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_bytes_14_first_page_12(self):
        start_time = time.time()
        with open("./tests/test_14.pdf", "rb") as pdf_file:
            images_from_bytes = convert_from_bytes(pdf_file.read(), first_page=12)
            self.assertTrue(len(images_from_bytes) == 3)
        print(
            "test_conversion_from_bytes_14_last_page_12: {} sec".format(
                (time.time() - start_time) / 14.0
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_path_14_first_page_12(self):
        start_time = time.time()
        images_from_path = convert_from_path("./tests/test_14.pdf", first_page=12)
        self.assertTrue(len(images_from_path) == 3)
        print(
            "test_conversion_from_path_14_first_page_12: {} sec".format(
                (time.time() - start_time) / 14.0
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_bytes_using_dir_14_first_page_12(self):
        start_time = time.time()
        with TemporaryDirectory() as path:
            with open("./tests/test_14.pdf", "rb") as pdf_file:
                images_from_bytes = convert_from_bytes(
                    pdf_file.read(), output_folder=path, first_page=12
                )
                self.assertTrue(len(images_from_bytes) == 3)
                [im.close() for im in images_from_bytes]
        print(
            "test_conversion_from_bytes_using_dir_14_first_page_12: {} sec".format(
                (time.time() - start_time) / 14.0
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_path_using_dir_14_first_page_12(self):
        start_time = time.time()
        with TemporaryDirectory() as path:
            images_from_path = convert_from_path(
                "./tests/test_14.pdf", output_folder=path, first_page=12
            )
            self.assertTrue(len(images_from_path) == 3)
            [im.close() for im in images_from_path]
        print(
            "test_conversion_from_path_using_dir_14_first_page_12: {} sec".format(
                (time.time() - start_time) / 14.0
            )
        )

    ## Test last page

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_bytes_14_last_page_12(self):
        start_time = time.time()
        with open("./tests/test_14.pdf", "rb") as pdf_file:
            images_from_bytes = convert_from_bytes(pdf_file.read(), last_page=12)
            self.assertTrue(len(images_from_bytes) == 12)
        print(
            "test_conversion_from_bytes_14_last_page_12: {} sec".format(
                (time.time() - start_time) / 14.0
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_path_14_last_page_12(self):
        start_time = time.time()
        images_from_path = convert_from_path("./tests/test_14.pdf", last_page=12)
        self.assertTrue(len(images_from_path) == 12)
        print(
            "test_conversion_from_path_14_last_page_12: {} sec".format(
                (time.time() - start_time) / 14.0
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_bytes_using_dir_14_last_page_12(self):
        start_time = time.time()
        with TemporaryDirectory() as path:
            with open("./tests/test_14.pdf", "rb") as pdf_file:
                images_from_bytes = convert_from_bytes(
                    pdf_file.read(), output_folder=path, last_page=12
                )
                self.assertTrue(len(images_from_bytes) == 12)
                [im.close() for im in images_from_bytes]
        print(
            "test_conversion_from_bytes_using_dir_14_last_page_12: {} sec".format(
                (time.time() - start_time) / 14.0
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_path_using_dir_14_last_page_12(self):
        start_time = time.time()
        with TemporaryDirectory() as path:
            images_from_path = convert_from_path(
                "./tests/test_14.pdf", output_folder=path, last_page=12
            )
            self.assertTrue(len(images_from_path) == 12)
            [im.close() for im in images_from_path]
        print(
            "test_conversion_from_path_using_dir_14_last_page_12: {} sec".format(
                (time.time() - start_time) / 14.0
            )
        )

    ## Test first and last page

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_bytes_14_first_page_2_last_page_12(self):
        start_time = time.time()
        with open("./tests/test_14.pdf", "rb") as pdf_file:
            images_from_bytes = convert_from_bytes(
                pdf_file.read(), first_page=2, last_page=12
            )
            self.assertTrue(len(images_from_bytes) == 11)
        print(
            "test_conversion_from_bytes_14_first_page_2_last_page_12: {} sec".format(
                (time.time() - start_time) / 14.0
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_path_14_first_page_2_last_page_12(self):
        start_time = time.time()
        images_from_path = convert_from_path(
            "./tests/test_14.pdf", first_page=2, last_page=12
        )
        self.assertTrue(len(images_from_path) == 11)
        print(
            "test_conversion_from_path_14_first_page_2_last_page_12: {} sec".format(
                (time.time() - start_time) / 14.0
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_bytes_using_dir_14_first_page_2_last_page_12(self):
        start_time = time.time()
        with TemporaryDirectory() as path:
            with open("./tests/test_14.pdf", "rb") as pdf_file:
                images_from_bytes = convert_from_bytes(
                    pdf_file.read(), output_folder=path, first_page=2, last_page=12
                )
                self.assertTrue(len(images_from_bytes) == 11)
                [im.close() for im in images_from_bytes]
        print(
            "test_conversion_from_bytes_using_dir_14_first_page_2_last_page_12: {} sec".format(
                (time.time() - start_time) / 14.0
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_path_using_dir_14_first_page_2_last_page_12(self):
        start_time = time.time()
        with TemporaryDirectory() as path:
            images_from_path = convert_from_path(
                "./tests/test_14.pdf", output_folder=path, first_page=2, last_page=12
            )
            self.assertTrue(len(images_from_path) == 11)
            [im.close() for im in images_from_path]
        print(
            "test_conversion_from_path_using_dir_14_first_page_2_last_page_12: {} sec".format(
                (time.time() - start_time) / 14.0
            )
        )

    ## Test output as jpeg

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_to_jpeg_from_bytes(self):
        start_time = time.time()
        with open("./tests/test.pdf", "rb") as pdf_file:
            images_from_bytes = convert_from_bytes(pdf_file.read(), fmt="jpg")
            self.assertTrue(images_from_bytes[0].format == "JPEG")
        print(
            "test_conversion_to_jpeg_from_bytes_14: {} sec".format(
                (time.time() - start_time) / 14.0
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_to_jpeg_from_path_using_dir(self):
        start_time = time.time()
        with TemporaryDirectory() as path:
            images_from_path = convert_from_path(
                "./tests/test.pdf", output_folder=path, fmt="jpeg"
            )
            self.assertTrue(images_from_path[0].format == "JPEG")
            [im.close() for im in images_from_path]
        print(
            "test_conversion_to_jpeg_from_path_using_dir_14: {} sec".format(
                (time.time() - start_time) / 14.0
            )
        )

    ## Test output as png

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_to_png_from_bytes(self):
        start_time = time.time()
        with open("./tests/test.pdf", "rb") as pdf_file:
            images_from_bytes = convert_from_bytes(pdf_file.read(), fmt="png")
            self.assertTrue(images_from_bytes[0].format == "PNG")
        print(
            "test_conversion_to_png_from_bytes_14: {} sec".format(
                (time.time() - start_time) / 14.0
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_to_png_from_path_using_dir(self):
        start_time = time.time()
        with TemporaryDirectory() as path:
            images_from_path = convert_from_path(
                "./tests/test.pdf", output_folder=path, fmt="png"
            )
            self.assertTrue(images_from_path[0].format == "PNG")
            [im.close() for im in images_from_path]
        print(
            "test_conversion_to_png_from_path_using_dir_14: {} sec".format(
                (time.time() - start_time) / 14.0
            )
        )

    ## Test output with not-empty output_folder

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_non_empty_output_folder(self):
        start_time = time.time()
        images_from_path = convert_from_path(
            "./tests/test.pdf", output_folder="./tests/"
        )
        self.assertTrue(len(images_from_path) == 1)
        [im.close() for im in images_from_path]
        [os.remove(im.filename) for im in images_from_path]
        print(
            "test_non_empty_output_folder: {} sec".format(
                (time.time() - start_time) / 14.0
            )
        )

    ## Test format that starts with a dot

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_format_that_starts_with_a_dot(self):
        start_time = time.time()
        with TemporaryDirectory() as path:
            with open("./tests/test.pdf", "rb") as pdf_file:
                images_from_bytes = convert_from_bytes(
                    pdf_file.read(), output_folder=path, fmt=".jpg"
                )
                self.assertTrue(len(images_from_bytes) == 1)
                [im.close() for im in images_from_bytes]
        print(
            "test_format_that_starts_with_a_dot: {} sec".format(
                time.time() - start_time
            )
        )

    ## Test locked PDF

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_locked_pdf_with_userpw_only(self):
        start_time = time.time()
        with TemporaryDirectory() as path:
            with open("./tests/test_locked_user_only.pdf", "rb") as pdf_file:
                images_from_bytes = convert_from_bytes(
                    pdf_file.read(), output_folder=path, fmt=".jpg", userpw="pdf2image"
                )
                self.assertTrue(len(images_from_bytes) == 1)
                [im.close() for im in images_from_bytes]
        print(
            "test_locked_pdf_with_userpw_only: {} sec".format(time.time() - start_time)
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_not_locked_pdf(self):
        start_time = time.time()
        with TemporaryDirectory() as path:
            with open("./tests/test.pdf", "rb") as pdf_file:
                images_from_bytes = convert_from_bytes(
                    pdf_file.read(), output_folder=path, fmt=".jpg", userpw="pdf2image"
                )
                self.assertTrue(len(images_from_bytes) == 1)
                [im.close() for im in images_from_bytes]
        print(
            "test_locked_pdf_with_userpw_only: {} sec".format(time.time() - start_time)
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_locked_pdf_with_ownerpw_only(self):
        start_time = time.time()
        with TemporaryDirectory() as path:
            with open("./tests/test_locked_owner_only.pdf", "rb") as pdf_file:
                # No need to pass a ownerpw because the absence of userpw means we can read it anyway
                images_from_bytes = convert_from_bytes(
                    pdf_file.read(), output_folder=path, fmt=".jpg"
                )
                self.assertTrue(len(images_from_bytes) == 1)
                [im.close() for im in images_from_bytes]
        print(
            "test_locked_pdf_with_ownerpw_only: {} sec".format(time.time() - start_time)
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_locked_pdf_with_ownerpw_and_userpw(self):
        start_time = time.time()
        with TemporaryDirectory() as path:
            with open("./tests/test_locked_both.pdf", "rb") as pdf_file:
                images_from_bytes = convert_from_bytes(
                    pdf_file.read(), output_folder=path, fmt=".jpg", userpw="pdf2image"
                )
                self.assertTrue(len(images_from_bytes) == 1)
                [im.close() for im in images_from_bytes]
        print(
            "test_locked_pdf_with_ownerpw_and_userpw: {} sec".format(
                time.time() - start_time
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_locked_pdf_with_ownerpw_and_userpw_forgotten(self):
        start_time = time.time()
        with TemporaryDirectory() as path:
            with open("./tests/test_locked_both_user_forgotten.pdf", "rb") as pdf_file:
                images_from_bytes = convert_from_bytes(
                    pdf_file.read(), output_folder=path, fmt=".jpg", ownerpw="pdf2image"
                )
                self.assertTrue(len(images_from_bytes) == 1)
                [im.close() for im in images_from_bytes]
        print(
            "test_locked_pdf_with_ownerpw_and_userpw_forgotten: {} sec".format(
                time.time() - start_time
            )
        )

    ## Tests cropbox

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_bytes_using_cropbox(self):
        start_time = time.time()
        with open("./tests/test.pdf", "rb") as pdf_file:
            images_from_bytes = convert_from_bytes(pdf_file.read(), use_cropbox=True)
            self.assertTrue(len(images_from_bytes) == 1)
        print(
            "test_conversion_from_bytes_using_cropbox: {} sec".format(
                time.time() - start_time
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_path_using_cropbox(self):
        start_time = time.time()
        images_from_path = convert_from_path("./tests/test.pdf", use_cropbox=True)
        self.assertTrue(len(images_from_path) == 1)
        print(
            "test_conversion_from_path_using_cropbox: {} sec".format(
                time.time() - start_time
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_bytes_using_dir_and_cropbox(self):
        start_time = time.time()
        with TemporaryDirectory() as path:
            with open("./tests/test.pdf", "rb") as pdf_file:
                images_from_bytes = convert_from_bytes(
                    pdf_file.read(), output_folder=path, use_cropbox=True
                )
                self.assertTrue(len(images_from_bytes) == 1)
                [im.close() for im in images_from_bytes]
        print(
            "test_conversion_from_bytes_using_dir_and_cropbox: {} sec".format(
                time.time() - start_time
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_path_using_dir_and_cropbox(self):
        start_time = time.time()
        with TemporaryDirectory() as path:
            images_from_path = convert_from_path(
                "./tests/test.pdf", output_folder=path, use_cropbox=True
            )
            self.assertTrue(len(images_from_path) == 1)
            [im.close() for im in images_from_path]
        print(
            "test_conversion_from_path_using_dir_and_cropbox: {} sec".format(
                time.time() - start_time
            )
        )

    ## Tests multithreading

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_bytes_14_with_4_threads(self):
        start_time = time.time()
        with open("./tests/test_14.pdf", "rb") as pdf_file:
            images_from_bytes = convert_from_bytes(pdf_file.read(), thread_count=4)
            self.assertTrue(len(images_from_bytes) == 14)
        print(
            "test_conversion_from_bytes_14_with_4_thread: {} sec".format(
                (time.time() - start_time) / 14.0
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_path_14_with_4_threads(self):
        start_time = time.time()
        images_from_path = convert_from_path("./tests/test_14.pdf", thread_count=4)
        self.assertTrue(len(images_from_path) == 14)
        print(
            "test_conversion_from_path_14_with_4_thread: {} sec".format(
                (time.time() - start_time) / 14.0
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_bytes_14_with_15_threads(self):
        start_time = time.time()
        with open("./tests/test_14.pdf", "rb") as pdf_file:
            images_from_bytes = convert_from_bytes(pdf_file.read(), thread_count=15)
            self.assertTrue(len(images_from_bytes) == 14)
        print(
            "test_conversion_from_bytes_14_with_15_thread: {} sec".format(
                (time.time() - start_time) / 14.0
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_path_14_with_0_threads(self):
        start_time = time.time()
        images_from_path = convert_from_path("./tests/test_14.pdf", thread_count=0)
        self.assertTrue(len(images_from_path) == 14)
        print(
            "test_conversion_from_path_14_with_4_thread: {} sec".format(
                (time.time() - start_time) / 14.0
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_bytes_using_dir_14_with_4_threads(self):
        start_time = time.time()
        with TemporaryDirectory() as path:
            with open("./tests/test_14.pdf", "rb") as pdf_file:
                images_from_bytes = convert_from_bytes(
                    pdf_file.read(), output_folder=path, thread_count=4
                )
                self.assertTrue(len(images_from_bytes) == 14)
                [im.close() for im in images_from_bytes]
        print(
            "test_conversion_from_bytes_using_dir_14_with_4_thread: {} sec".format(
                (time.time() - start_time) / 14.0
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_path_using_dir_14_with_4_threads(self):
        start_time = time.time()
        with TemporaryDirectory() as path:
            images_from_path = convert_from_path(
                "./tests/test_14.pdf", output_folder=path, thread_count=4
            )
            self.assertTrue(len(images_from_path) == 14)
            [im.close() for im in images_from_path]
        print(
            "test_conversion_from_path_using_dir_14_with_4_thread: {} sec".format(
                (time.time() - start_time) / 14.0
            )
        )

    @profile
    @unittest.skipIf(
        os.environ.get("CI") == "true",
        "Skipping this test on CI.",
    )
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_bytes_241_with_4_threads(self):  # pragma: no cover
        start_time = time.time()
        with open("./tests/test_241.pdf", "rb") as pdf_file:
            images_from_bytes = convert_from_bytes(pdf_file.read(), thread_count=4)
            self.assertTrue(len(images_from_bytes) == 241)
        print(
            "test_conversion_from_bytes_241_with_4_thread: {} sec".format(
                (time.time() - start_time) / 241.0
            )
        )

    @profile
    @unittest.skipIf(
        os.environ.get("CI") == "true",
        "Skipping this test on CI.",
    )
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_path_241_with_4_threads(self):  # pragma: no cover
        start_time = time.time()
        images_from_path = convert_from_path("./tests/test_241.pdf", thread_count=4)
        self.assertTrue(len(images_from_path) == 241)
        print(
            "test_conversion_from_path_241_with_4_thread: {} sec".format(
                (time.time() - start_time) / 241.0
            )
        )

    @profile
    @unittest.skipIf(
        os.environ.get("CI") == "true",
        "Skipping this test on CI.",
    )
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_bytes_using_dir_241_with_4_threads(
        self,
    ):  # pragma: no cover
        start_time = time.time()
        with TemporaryDirectory() as path:
            with open("./tests/test_241.pdf", "rb") as pdf_file:
                images_from_bytes = convert_from_bytes(
                    pdf_file.read(), output_folder=path, thread_count=4
                )
                self.assertTrue(len(images_from_bytes) == 241)
                [im.close() for im in images_from_bytes]
        print(
            "test_conversion_from_bytes_using_dir_241_with_4_thread: {} sec".format(
                (time.time() - start_time) / 241.0
            )
        )

    @profile
    @unittest.skipIf(
        os.environ.get("CI") == "true",
        "Skipping this test on CI.",
    )
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_path_using_dir_241_with_4_threads(
        self,
    ):  # pragma: no cover
        start_time = time.time()
        with TemporaryDirectory() as path:
            images_from_path = convert_from_path(
                "./tests/test_241.pdf", output_folder=path, thread_count=4
            )
            self.assertTrue(len(images_from_path) == 241)
            [im.close() for im in images_from_path]
        print(
            "test_conversion_from_path_using_dir_241_with_4_thread: {} sec".format(
                (time.time() - start_time) / 241.0
            )
        )

    # Testing custom exceptions

    @unittest.skipIf(POPPLER_INSTALLED, "Poppler is installed, skipping.")
    def test_pdfinfo_not_installed_throws(self):
        start_time = time.time()
        try:
            images_from_path = convert_from_path("./tests/test_14.pdf")
            raise Exception("This should not happen")
        except PDFInfoNotInstalledError as ex:
            pass

        print(
            "test_pdfinfo_not_installed_throws: {} sec".format(
                (time.time() - start_time) / 14.0
            )
        )

    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_missingfonterror_throws(self):
        start_time = time.time()
        try:
            images_from_path = convert_from_path("./tests/test_strict.pdf", strict=True)
            raise Exception("This should not happen")
        except PDFSyntaxError as ex:
            pass

        print("test_syntaxerror_throws: {} sec".format(time.time() - start_time))

    # Test transparent

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_bytes_using_transparent(self):
        start_time = time.time()
        with open("./tests/test.pdf", "rb") as pdf_file:
            images_from_bytes = convert_from_bytes(
                pdf_file.read(), transparent=True, fmt="png"
            )
            self.assertTrue(len(images_from_bytes) == 1)
        print(
            "test_conversion_from_bytes_using_transparent: {} sec".format(
                time.time() - start_time
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_path_using_transparent(self):
        start_time = time.time()
        images_from_path = convert_from_path(
            "./tests/test.pdf", transparent=True, fmt="png"
        )
        self.assertTrue(len(images_from_path) == 1)
        print(
            "test_conversion_from_path_using_transparent: {} sec".format(
                time.time() - start_time
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_bytes_using_dir_and_transparent(self):
        start_time = time.time()
        with TemporaryDirectory() as path:
            with open("./tests/test.pdf", "rb") as pdf_file:
                images_from_bytes = convert_from_bytes(
                    pdf_file.read(), output_folder=path, transparent=True, fmt="png"
                )
                self.assertTrue(len(images_from_bytes) == 1)
                [im.close() for im in images_from_bytes]
        print(
            "test_conversion_from_bytes_using_dir_and_transparent: {} sec".format(
                time.time() - start_time
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_path_using_dir_and_transparent(self):
        start_time = time.time()
        with TemporaryDirectory() as path:
            images_from_path = convert_from_path(
                "./tests/test.pdf", output_folder=path, transparent=True, fmt="png"
            )
            self.assertTrue(len(images_from_path) == 1)
            [im.close() for im in images_from_path]
        print(
            "test_conversion_from_path_using_dir_and_transparent: {} sec".format(
                time.time() - start_time
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_transparent_without_png(self):
        start_time = time.time()
        images_from_path = convert_from_path("./tests/test.pdf", transparent=True)
        self.assertTrue(len(images_from_path) == 1)
        [im.close() for im in images_from_path]
        print(
            "test_conversion_from_path_using_transparent_without_png: {} sec".format(
                time.time() - start_time
            )
        )

    ## Test output as TIFF

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_to_tiff_from_bytes(self):
        start_time = time.time()
        with open("./tests/test.pdf", "rb") as pdf_file:
            images_from_bytes = convert_from_bytes(pdf_file.read(), fmt="tiff")
            self.assertTrue(images_from_bytes[0].format == "TIFF")
        print(
            "test_conversion_to_tiff_from_bytes_14: {} sec".format(
                (time.time() - start_time) / 14.0
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_to_tiff_from_path_using_dir(self):
        start_time = time.time()
        with TemporaryDirectory() as path:
            images_from_path = convert_from_path(
                "./tests/test.pdf", output_folder=path, fmt="tiff"
            )
            self.assertTrue(images_from_path[0].format == "TIFF")
            [im.close() for im in images_from_path]
        print(
            "test_conversion_to_tiff_from_path_using_dir_14: {} sec".format(
                (time.time() - start_time) / 14.0
            )
        )

    ## Test hanging file handles

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    @unittest.skipIf(not os.name == "posix", "This test only works on posix systems")
    def test_close_tempfile_after_conversion(self):
        start_time = time.time()
        with open("./tests/test.pdf", "rb") as pdf_file:
            fd_count_before = len(
                subprocess.check_output(
                    ["ls", "-l", "/proc/" + str(os.getpid()) + "/fd"]
                )
                .decode("utf8")
                .split("\n")
            )
            pdf_data = pdf_file.read()
            images_from_bytes = []
            for i in range(50):
                images_from_bytes.extend(convert_from_bytes(pdf_data))
            # Closing the images
            [im.close() for im in images_from_bytes]
            pid = os.getpid()
            fd_count_after = len(
                subprocess.check_output(
                    ["ls", "-l", "/proc/" + str(os.getpid()) + "/fd"]
                )
                .decode("utf8")
                .split("\n")
            )
            # Add an error margin
            self.assertTrue(abs(fd_count_before - fd_count_after) <= 3)
        print(
            "test_close_tempfile_after_conversion: {} sec".format(
                time.time() - start_time
            )
        )

    ## Test poppler_path

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    @unittest.skipIf(not os.name == "posix", "This test only works on posix systems")
    def test_use_poppler_path(self):
        os.mkdir("./bin")
        shutil.copy("/usr/bin/pdftoppm", "./bin")
        shutil.copy("/usr/bin/pdfinfo", "./bin")
        start_time = time.time()
        try:
            images_from_path = convert_from_path(
                "./tests/test.pdf", poppler_path="./bin"
            )
        finally:
            shutil.rmtree("./bin")
        self.assertTrue(len(images_from_path) == 1)
        [im.close() for im in images_from_path]
        print(
            "test_conversion_from_path_using_poppler_path: {} sec".format(
                time.time() - start_time
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    @unittest.skipIf(not os.name == "posix", "This test only works on posix systems")
    def test_use_poppler_path_with_trailing_slash(self):
        os.mkdir("./bin")
        shutil.copy("/usr/bin/pdftoppm", "./bin")
        shutil.copy("/usr/bin/pdfinfo", "./bin")
        start_time = time.time()
        try:
            images_from_path = convert_from_path(
                "./tests/test.pdf", poppler_path="./bin/"
            )
        finally:
            shutil.rmtree("./bin")
        self.assertTrue(len(images_from_path) == 1)
        [im.close() for im in images_from_path]
        print(
            "test_conversion_from_path_using_poppler_path_with_trailing_slash: {} sec".format(
                time.time() - start_time
            )
        )

    ## Test first page greater or equal to last_page

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_path_14_first_page_1_last_page_1(self):
        start_time = time.time()
        images_from_path = convert_from_path(
            "./tests/test_14.pdf", first_page=1, last_page=1
        )
        self.assertTrue(len(images_from_path) == 1)
        print(
            "test_conversion_from_path_14_first_page_1_last_page_1: {} sec".format(
                (time.time() - start_time) / 14.0
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_path_14_first_page_12_last_page_1(self):
        start_time = time.time()
        images_from_path = convert_from_path(
            "./tests/test_14.pdf", first_page=12, last_page=1
        )
        self.assertTrue(len(images_from_path) == 0)
        print(
            "test_conversion_from_path_14_first_page_12_last_page_1: {} sec".format(
                (time.time() - start_time) / 14.0
            )
        )

    ## Test singlefile

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_bytes_using_dir_single_file(self):
        start_time = time.time()
        with TemporaryDirectory() as path:
            with open("./tests/test.pdf", "rb") as pdf_file:
                images_from_bytes = convert_from_bytes(
                    pdf_file.read(),
                    output_folder=path,
                    output_file="test",
                    single_file=True,
                )
                self.assertTrue(len(images_from_bytes) == 1)
                self.assertTrue(
                    images_from_bytes[0].filename == os.path.join(path, "test.ppm")
                )
                [im.close() for im in images_from_bytes]
        print(
            "test_conversion_from_bytes_using_dir_single_file: {} sec".format(
                time.time() - start_time
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_path_using_dir_single_file(self):
        start_time = time.time()
        with TemporaryDirectory() as path:
            images_from_path = convert_from_path(
                "./tests/test.pdf",
                output_folder=path,
                output_file="test",
                single_file=True,
            )
            self.assertTrue(len(images_from_path) == 1)
            self.assertTrue(
                images_from_path[0].filename == os.path.join(path, "test.ppm")
            )
            [im.close() for im in images_from_path]
        print(
            "test_conversion_from_path_using_dir_single_file: {} sec".format(
                time.time() - start_time
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_path_using_dir_14_single_file(self):
        start_time = time.time()
        with TemporaryDirectory() as path:
            images_from_path = convert_from_path(
                "./tests/test_14.pdf",
                output_folder=path,
                output_file="test",
                single_file=True,
            )
            self.assertTrue(len(images_from_path) == 1)
            self.assertTrue(
                images_from_path[0].filename == os.path.join(path, "test.ppm")
            )
            [im.close() for im in images_from_path]
        print(
            "test_conversion_from_path_using_dir_14_single_file: {} sec".format(
                (time.time() - start_time) / 14.0
            )
        )

    ## Test file with same name in directory

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_path_using_dir_with_containing_file_with_same_name(self):
        start_time = time.time()
        with TemporaryDirectory() as path:
            shutil.copyfile("./tests/test.pdf", os.path.join(path, "test.pdf"))
            images_from_path = convert_from_path(
                "./tests/test.pdf", output_folder=path, output_file="test"
            )
            self.assertTrue(len(images_from_path) == 1)
            self.assertTrue(
                images_from_path[0].filename == os.path.join(path, "test0001-1.ppm")
            )
            [im.close() for im in images_from_path]
        print(
            "test_conversion_from_path_using_dir_single_file: {} sec".format(
                time.time() - start_time
            )
        )

    ## Test grayscale option

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_to_grayscale_from_bytes(self):
        start_time = time.time()
        with open("./tests/test_14.pdf", "rb") as pdf_file:
            images_from_bytes = convert_from_bytes(pdf_file.read(), grayscale=True)
            self.assertTrue(images_from_bytes[0].mode == "L")
        print(
            "test_conversion_to_grayscale_from_bytes_14: {} sec".format(
                (time.time() - start_time) / 14.0
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_to_grayscale_from_path(self):
        start_time = time.time()
        images_from_path = convert_from_path("./tests/test_14.pdf", grayscale=True)
        self.assertTrue(images_from_path[0].mode == "L")
        [im.close() for im in images_from_path]
        print(
            "test_conversion_to_grayscale_from_path_14: {} sec".format(
                (time.time() - start_time) / 14.0
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_to_grayscale_from_path_using_dir(self):
        start_time = time.time()
        with TemporaryDirectory() as path:
            images_from_path = convert_from_path(
                "./tests/test_14.pdf", output_folder=path, grayscale=True
            )
            self.assertTrue(images_from_path[0].mode == "L")
            [im.close() for im in images_from_path]
        print(
            "test_conversion_to_grayscale_from_path_using_dir_14: {} sec".format(
                (time.time() - start_time) / 14.0
            )
        )

    ## Test pathlib support

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_pathlib_path_using_dir(self):
        start_time = time.time()
        with TemporaryDirectory() as path:
            images_from_path = convert_from_path(
                pathlib.Path("./tests/test.pdf"),
                output_folder=pathlib.Path(path),
                poppler_path=get_poppler_path(),
            )
            self.assertTrue(len(images_from_path) == 1)
            [im.close() for im in images_from_path]
        print(
            "test_conversion_from_pathlib_path_using_dir: {} sec".format(
                time.time() - start_time
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_pathlib_path_14(self):
        start_time = time.time()
        images_from_path = convert_from_path(pathlib.Path("./tests/test_14.pdf"))
        self.assertTrue(len(images_from_path) == 14)
        print(
            "test_conversion_from_pathlib_path_14: {} sec".format(
                (time.time() - start_time) / 14.0
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_pathlib_path_using_dir_14(self):
        start_time = time.time()
        with TemporaryDirectory() as path:
            images_from_path = convert_from_path(
                pathlib.Path("./tests/test_14.pdf"),
                output_folder=pathlib.Path(path),
                poppler_path=get_poppler_path(),
            )
            self.assertTrue(len(images_from_path) == 14)
            [im.close() for im in images_from_path]
        print(
            "test_conversion_from_pathlib_path_using_dir_14: {} sec".format(
                (time.time() - start_time) / 14.0
            )
        )

    ## Test jpegopt parameter

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_path_with_quality(self):
        start_time = time.time()
        images_from_path = convert_from_path(
            "./tests/test.pdf", fmt="jpeg", jpegopt={"quality": 100}
        )
        self.assertTrue(len(images_from_path) == 1)
        print(
            "test_conversion_from_path_with_quality: {} sec".format(
                time.time() - start_time
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_bytes_with_quality(self):
        start_time = time.time()
        with open("./tests/test.pdf", "rb") as pdf_file:
            images_from_bytes = convert_from_bytes(
                pdf_file.read(), fmt="jpg", jpegopt={"quality": 100}
            )
            self.assertTrue(len(images_from_bytes) == 1)
        print(
            "test_conversion_from_bytes_with_quality: {} sec".format(
                time.time() - start_time
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_path_with_quality_and_progressive(self):
        start_time = time.time()
        images_from_path = convert_from_path(
            "./tests/test.pdf",
            fmt="jpeg",
            jpegopt={"quality": 100, "progressive": True},
        )
        self.assertTrue(len(images_from_path) == 1)
        print(
            "test_conversion_from_path_with_quality_and_progressive: {} sec".format(
                time.time() - start_time
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_path_with_quality_and_not_progressive(self):
        start_time = time.time()
        images_from_path = convert_from_path(
            "./tests/test.pdf",
            fmt="jpeg",
            jpegopt={"quality": 100, "progressive": False},
        )
        self.assertTrue(len(images_from_path) == 1)
        print(
            "test_conversion_from_path_with_quality_and_progressive: {} sec".format(
                time.time() - start_time
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_bytes_with_quality_and_progressive(self):
        start_time = time.time()
        with open("./tests/test.pdf", "rb") as pdf_file:
            images_from_bytes = convert_from_bytes(
                pdf_file.read(),
                fmt="jpg",
                jpegopt={"quality": 100, "progressive": True},
            )
            self.assertTrue(len(images_from_bytes) == 1)
        print(
            "test_conversion_from_bytes_with_quality_and_progressive: {} sec".format(
                time.time() - start_time
            )
        )

    @profile
    @unittest.skipIf(POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_bytes_with_quality_and_not_progressive(self):
        start_time = time.time()
        with open("./tests/test.pdf", "rb") as pdf_file:
            try:
                images_from_bytes = convert_from_bytes(
                    pdf_file.read(), fmt="jpg", jpegopt={"quality": 100}
                )
            except PDFInfoNotInstalledError:
                pass
        print(
            "test_conversion_from_bytes_with_quality_and_poppler_not_installed: {} sec".format(
                time.time() - start_time
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_path_with_quality_and_progressive_and_optimize(self):
        start_time = time.time()
        images_from_path = convert_from_path(
            "./tests/test.pdf",
            fmt="jpeg",
            jpegopt={"quality": 100, "progressive": True, "optimize": True},
        )
        self.assertTrue(len(images_from_path) == 1)
        print(
            "test_conversion_from_path_with_quality_and_progressive_and_optimize: {} sec".format(
                time.time() - start_time
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_bytes_with_quality_and_progressive_and_optimize(self):
        start_time = time.time()
        with open("./tests/test.pdf", "rb") as pdf_file:
            images_from_bytes = convert_from_bytes(
                pdf_file.read(),
                fmt="jpg",
                jpegopt={"quality": 100, "progressive": True, "optimize": True},
            )
            self.assertTrue(len(images_from_bytes) == 1)
        print(
            "test_conversion_from_bytes_with_quality_and_progressive_and_optimize: {} sec".format(
                time.time() - start_time
            )
        )

    ## Test size parameter

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_path_with_int_size(self):
        start_time = time.time()
        images_from_path = convert_from_path("./tests/test.pdf", size=400)
        self.assertTrue(images_from_path[0].size[1] == 400)
        self.assertTrue(len(images_from_path) == 1)
        print(
            "test_conversion_from_path_with_int_size: {} sec".format(
                time.time() - start_time
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_path_with_1d_tuple_size(self):
        start_time = time.time()
        images_from_path = convert_from_path("./tests/test.pdf", size=(400,))
        self.assertTrue(images_from_path[0].size[1] == 400)
        self.assertTrue(len(images_from_path) == 1)
        print(
            "test_conversion_from_path_with_1d_tuple_size: {} sec".format(
                time.time() - start_time
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_path_with_2d_tuple_size(self):
        start_time = time.time()
        images_from_path = convert_from_path("./tests/test.pdf", size=(400, 400))
        self.assertTrue(images_from_path[0].size == (400, 400))
        self.assertTrue(len(images_from_path) == 1)
        print(
            "test_conversion_from_path_with_2d_tuple_size: {} sec".format(
                time.time() - start_time
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_path_with_invalid_size(self):
        start_time = time.time()
        try:
            images_from_path = convert_from_path("./tests/test.pdf", size="bad value")
            raise Exception("This should not happen")
        except ValueError:
            pass
        print(
            "test_conversion_from_path_with_invalid_size: {} sec".format(
                time.time() - start_time
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_path_with_2d_tuple_size_with_None_width(self):
        start_time = time.time()
        images_from_path = convert_from_path("./tests/test.pdf", size=(None, 400))
        self.assertTrue(images_from_path[0].size[0] == 310)
        self.assertTrue(images_from_path[0].size[1] == 400)
        self.assertTrue(len(images_from_path) == 1)
        print(
            "test_conversion_from_path_with_2d_tuple_size_with_None_width: {} sec".format(
                time.time() - start_time
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_path_with_2d_tuple_size_with_None_height(self):
        start_time = time.time()
        images_from_path = convert_from_path("./tests/test.pdf", size=(400, None))
        self.assertTrue(images_from_path[0].size[0] == 400)
        self.assertTrue(images_from_path[0].size[1] == 518)
        self.assertTrue(len(images_from_path) == 1)
        print(
            "test_conversion_from_path_with_2d_tuple_size_with_None_height: {} sec".format(
                time.time() - start_time
            )
        )

    ## Test hide annotations parameter

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_path_with_hide_annotations(self):
        images_from_path = convert_from_path(
            "./tests/test_annotations.pdf", hide_annotations=True
        )
        start_time = time.time()
        self.assertTrue(len(images_from_path) == 1)
        print(
            "test_conversion_from_path_with_hide_annotations: {} sec".format(
                time.time() - start_time
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_bytes_with_hide_annotations(self):
        start_time = time.time()
        with open("./tests/test_annotations.pdf", "rb") as pdf_file:
            images_from_bytes = convert_from_bytes(
                pdf_file.read(),
                hide_annotations=True,
            )
            self.assertTrue(len(images_from_bytes) == 1)
        print(
            "test_conversion_from_bytes_with_hide_annotations: {} sec".format(
                time.time() - start_time
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_path_with_hide_annotations_with_invalid_arg_combination(
        self,
    ):
        start_time = time.time()
        try:
            images_from_path = convert_from_path(
                "./tests/test_annotations.pdf",
                hide_annotations=True,
                use_pdftocairo=True,
            )
            raise Exception("This should not happen")
        except NotImplementedError:
            pass
        print(
            "test_conversion_from_path_with_hide_annotations_with_invalid_arg_combination: {} sec".format(
                time.time() - start_time
            )
        )

    ## Test pdfinfo

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_pdfinfo_from_path(self):
        start_time = time.time()
        info = pdfinfo_from_path("./tests/test.pdf")
        self.assertTrue(info.get("Pages", 0) == 1)
        print("test_pdfinfo_from_path: {} sec".format(time.time() - start_time))

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_pdfinfo_from_bytes(self):
        start_time = time.time()
        with open("./tests/test.pdf", "rb") as fh:
            info = pdfinfo_from_bytes(fh.read())
        self.assertTrue(info.get("Pages", 0) == 1)
        print("test_pdfinfo_from_bytes: {} sec".format(time.time() - start_time))

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_pdfinfo_from_path_241(self):
        start_time = time.time()
        info = pdfinfo_from_path("./tests/test_241.pdf")
        self.assertTrue(info.get("Pages", 0) == 241)
        print("test_pdfinfo_from_path_241: {} sec".format(time.time() - start_time))

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_pdfinfo_from_bytes_241(self):
        start_time = time.time()
        with open("./tests/test_241.pdf", "rb") as fh:
            info = pdfinfo_from_bytes(fh.read())
        self.assertTrue(info.get("Pages", 0) == 241)
        print("test_pdfinfo_from_bytes_241: {} sec".format(time.time() - start_time))

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_pdfinfo_from_path_invalid(self):
        start_time = time.time()
        try:
            info = pdfinfo_from_path("./tests/test.jpg")
            raise Exception("This should not happen")
        except PDFPageCountError:
            pass
        print("test_pdfinfo_from_path_241: {} sec".format(time.time() - start_time))

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_pdfinfo_from_bytes_invalid(self):
        start_time = time.time()
        try:
            with open("./tests/test.jpg", "rb") as fh:
                info = pdfinfo_from_bytes(fh.read())
            raise Exception("This should not happen")
        except PDFPageCountError:
            pass
        print("test_pdfinfo_from_path_241: {} sec".format(time.time() - start_time))

    # Test conversion with paths_only

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_path_using_dir_paths_only(self):
        start_time = time.time()
        with TemporaryDirectory() as path:
            images_from_path = convert_from_path(
                "./tests/test.pdf", output_folder=path, paths_only=True
            )
            self.assertTrue(len(images_from_path) == 1)
            self.assertTrue(type(images_from_path[0]) == str)
        print(
            "test_conversion_from_path_using_dir: {} sec".format(
                time.time() - start_time
            )
        )

    # Test for issue #125
    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed")
    def test_multithread_conversion(self):
        start_time = time.time()
        files = [
            "./tests/test.pdf",
        ] * 50
        with Pool(10) as p:
            res = p.map(convert_from_path, files)
        self.assertTrue(len(res) == 50)
        print("test_multithread_conversion: {} sec".format(time.time() - start_time))

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_path_with_use_pdftocairo(self):
        start_time = time.time()
        images_from_path = convert_from_path("./tests/test.pdf", use_pdftocairo=True)
        self.assertTrue(len(images_from_path) == 1)
        print(
            "test_conversion_from_path_with_use_pdftocairo: {} sec".format(
                time.time() - start_time
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_from_bytes_with_use_pdftocairo(self):
        start_time = time.time()
        with open("./tests/test.pdf", "rb") as fh:
            images_from_bytes = convert_from_bytes(fh.read(), use_pdftocairo=True)
        self.assertTrue(len(images_from_bytes) == 1)
        print(
            "test_conversion_from_bytes_with_use_pdftocairo: {} sec".format(
                time.time() - start_time
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_pdfinfo_rawdates(self):
        start_time = time.time()
        info = pdfinfo_from_path("./tests/test.pdf", rawdates=True)
        self.assertTrue("D:" in info["CreationDate"])
        print("test_pdfinfo_rawdates: {} sec".format(time.time() - start_time))

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_pdfinfo_locked_pdf_with_userpw_only(self):
        start_time = time.time()
        with TemporaryDirectory() as path:
            with open("./tests/test_locked_user_only.pdf", "rb") as pdf_file:
                info = pdfinfo_from_bytes(pdf_file.read(), userpw="pdf2image")
                self.assertTrue("CreationDate" in info)
        print(
            "test_pdfinfo_locked_pdf_with_userpw_only: {} sec".format(
                time.time() - start_time
            )
        )

    @profile
    def test_convert_from_functions_same_number_of_parameters(self):
        start_time = time.time()
        self.assertEqual(
            len(signature(convert_from_path).parameters),
            len(signature(convert_from_bytes).parameters),
        )
        print(
            "test_convert_from_functions_same_number_of_parameters: {} sec".format(
                time.time() - start_time
            )
        )

    @profile
    def test_pdfinfo_functions_same_number_of_parameters(self):
        start_time = time.time()
        self.assertEqual(
            len(signature(pdfinfo_from_path).parameters),
            len(signature(pdfinfo_from_bytes).parameters),
        )
        print(
            "test_pdfinfo_functions_same_number_of_parameters: {} sec".format(
                time.time() - start_time
            )
        )

    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_timeout_pdfinfo_from_path_241(self):
        start_time = time.time()
        with self.assertRaises(PDFPopplerTimeoutError):
            info = pdfinfo_from_path("./tests/test_241.pdf", timeout=0.00001)
        print(
            "test_timeout_pdfinfo_from_path_241: {} sec".format(
                time.time() - start_time
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_timeout_convert_from_path_241(self):
        start_time = time.time()
        with self.assertRaises(PDFPopplerTimeoutError):
            imgs = convert_from_path("./tests/test_241.pdf", timeout=1)
        print(
            "test_timeout_convert_from_path_241: {} sec".format(
                time.time() - start_time
            )
        )

    @profile
    @unittest.skipIf(not POPPLER_INSTALLED, "Poppler is not installed!")
    def test_pdfinfo_first_and_last_page(self):
        start_time = time.time()
        info_first_path = pdfinfo_from_path("./tests/test_14.pdf", first_page=1, last_page=2)

        self.assertIn("Page    1 rot", info_first_path)

        print(
            "test_pdfinfo_first_and_last_page: {} sec".format(
                time.time() - start_time
            )
        )

    @unittest.skipUnless(POPPLER_INSTALLED, "Poppler is not installed!")
    def test_pdfinfo_boxes(self):
        pdf = pathlib.Path("tests/test_241.pdf")
        directory = get_poppler_path()
        boxes = ("MediaBox", "CropBox", "BleedBox", "TrimBox", "ArtBox")
        default = pdfinfo_from_path(pdf, poppler_path=directory)
        self.assertTrue(set(boxes).isdisjoint(default))
        info = pdfinfo_from_path(pdf, poppler_path=directory, box=True)
        self.assertEqual(info["Pages"], 241)
        self.assertEqual(
            list(map(float, info["CropBox"].split())), [113.39, 255.12, 498.61, 780.66]
        )
        self.assertNotEqual(info["CropBox"], info["MediaBox"])

        ranged = pdfinfo_from_bytes(
            pdf.read_bytes(),
            poppler_path=pathlib.PurePath(directory),
            first_page=1,
            last_page=2,
            box=True,
        )
        self.assertEqual(ranged["Pages"], 241)
        for box in boxes:
            self.assertEqual(ranged["Page    1 " + box], info[box])
            self.assertIn("Page    2 " + box, ranged)
            self.assertNotIn("Page    3 " + box, ranged)

    @unittest.skipUnless(POPPLER_INSTALLED, "Poppler is not installed!")
    def test_poppler_child_environment(self):
        directory = get_poppler_path()
        key = "PATH" if os.name == "nt" else "LD_LIBRARY_PATH"
        original = os.environ.get(key)
        with patch("pdf2image.pdf2image.Popen", wraps=subprocess.Popen) as popen:
            pdfinfo_from_path(pathlib.PurePath("tests/test.pdf"), poppler_path=directory)
            _get_poppler_version("pdftoppm", poppler_path=directory)
        self.assertEqual(popen.call_count, 2)
        self.assertEqual(os.environ.get(key), original)
        for args, kwargs in popen.call_args_list:
            self.assertTrue(all(isinstance(arg, str) for arg in args[0]))
            expected = os.pathsep.join(filter(None, [str(directory), original]))
            self.assertEqual(kwargs["env"][key], expected)
            if os.name == "nt":
                startup = kwargs["startupinfo"]
                self.assertTrue(startup.dwFlags & subprocess.STARTF_USESHOWWINDOW)
                self.assertEqual(startup.wShowWindow, subprocess.SW_HIDE)

    @unittest.skipUnless(POPPLER_INSTALLED, "Poppler is not installed!")
    def test_pdfinfo_bytes_path(self):
        self.assertEqual(pdfinfo_from_path(b"tests/test.pdf")["Pages"], 1)

    def test_pdfinfo_embedded_nul(self):
        with self.assertRaises(PDFPageCountError) as caught:
            pdfinfo_from_path("tests/test.pdf\0")
        self.assertIsInstance(caught.exception.__context__, ValueError)

    @unittest.skipUnless(POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_reaps_workers_on_parse_error(self):
        self._check_worker_cleanup(ValueError, "Truncated Netpbm raster")

    @unittest.skipUnless(POPPLER_INSTALLED, "Poppler is not installed!")
    def test_conversion_reaps_workers_on_communication_error(self):
        self._check_worker_cleanup(OSError, "interrupted read")

    def _check_worker_cleanup(self, error, message):
        workers = []

        def fail_read(timeout):
            self.assertIsNone(workers[1].poll())
            raise OSError("interrupted read")

        def launch(command, **kwargs):
            proc = subprocess.Popen(command, **kwargs)
            if "-r" in command:
                if not workers and error is OSError:
                    proc.communicate = fail_read
                workers.append(proc)
            return proc

        def parse_truncated(data):
            # Worker 1 cannot finish writing its multi-MiB raster to an unread pipe.
            self.assertIsNone(workers[1].poll())
            return parsers.parse_buffer_to_ppm(data[:-1])

        with patch("pdf2image.pdf2image.Popen", launch), patch(
            "pdf2image.pdf2image.parse_buffer_to_ppm", parse_truncated
        ):
            try:
                with self.assertRaisesRegex(error, message):
                    convert_from_path("tests/test_14.pdf", last_page=2, thread_count=2)
                self.assertEqual(len(workers), 2)
                for proc in workers:
                    # Check before polling, which could itself reap the child.
                    self.assertIsNotNone(proc.returncode)
                    self.assertTrue(proc.stdout.closed)
                    self.assertTrue(proc.stderr.closed)
            finally:
                for proc in workers:
                    if proc.returncode is None:
                        with proc:
                            proc.kill()


class BufferParsers(unittest.TestCase):
    @staticmethod
    def encode(fmt, color, **options):
        out = BytesIO()
        Image.new("RGB", (32, 24), color).save(out, fmt, **options)
        return out.getvalue()

    def test_png_embedded_iend(self):
        metadata = PngImagePlugin.PngInfo()
        metadata.add_text("comment", "IENDabcdZPNG")
        first = self.encode("PNG", "red", pnginfo=metadata)
        second = self.encode("PNG", "blue")
        images = parsers.parse_buffer_to_png(first + second)
        self.assertEqual(len(images), 2)
        self.assertEqual(images[1].getpixel((0, 0)), (0, 0, 255))
        self.assertEqual(images[0].getpixel((0, 0)), (255, 0, 0))
        self.assertEqual(images[0].info["comment"], "IENDabcdZPNG")

    def test_jpeg_thumbnail_and_progressive_scans(self):
        def segment(marker, payload):
            return marker + (len(payload) + 2).to_bytes(2, "big") + payload

        thumbnail = self.encode("JPEG", "green")
        first = self.encode("JPEG", "red")
        second = self.encode("JPEG", "blue", progressive=True)
        app1 = segment(b"\xff\xe1", b"Exif\0\0II*\0\x08\0\0\0" + b"\0" * 6 + thumbnail)
        comment = segment(b"\xff\xfe", b"before\xff\xd9after")
        last_scan = second.rindex(b"\xff\xda")
        self.assertGreater(last_scan, second.index(b"\xff\xda"))
        baseline = first[:2] + app1 + first[2:]
        progressive = second[:last_scan] + comment + second[last_scan:]
        pages = parsers.parse_buffer_to_jpeg(baseline + progressive)
        self.assertEqual(len(pages), 2)
        for page, original in zip(pages, (first, second)):
            with Image.open(BytesIO(original)) as reference:
                self.assertEqual(page.tobytes(), reference.tobytes())

    def test_jpeg_fill_before_soi(self):
        first = self.encode("JPEG", "red")
        second = self.encode("JPEG", "blue", progressive=True)
        for data, originals in (
            (b"\xff\xff" + first, [first]),
            (first + b"\xff" + second, [first, second]),
        ):
            with self.subTest(pages=len(originals)):
                pages = parsers.parse_buffer_to_jpeg(data)
                self.assertEqual(len(pages), len(originals))
                for page, original in zip(pages, originals):
                    with Image.open(BytesIO(original)) as reference:
                        self.assertEqual(page.tobytes(), reference.tobytes())
        with self.assertRaises(ValueError):
            parsers.parse_buffer_to_jpeg(first + b"\xff\xff")

    def test_netpbm_headers_and_binary_samples(self):
        for magic, parse, raster, wide, expected in (
            (b"P5", parsers.parse_buffer_to_pgm, b"\n", b"\x12\x34", 0x1234),
            (
                b"P6",
                parsers.parse_buffer_to_ppm,
                b"\n# ",
                b"\0\0\x80\0\xff\xff",
                (0, 128, 255),
            ),
        ):
            with self.subTest(magic=magic):
                header = magic + b"\t#" + b"x" * 80 + b"\r\n1#width\r1\v255\r"
                high = magic + b"\r\n1 1\f65535#maxval\r\n"
                images = parse(header + raster + high + wide)
                self.assertEqual(len(images), 2)
                self.assertEqual(images[1].getpixel((0, 0)), expected)
                self.assertEqual(images[0].tobytes(), raster)

    def test_netpbm_first_pixel_after_one_separator(self):
        for header, parse, channels in (
            (b"P5 1 1 255", parsers.parse_buffer_to_pgm, 1),
            (b"P6 1 1 255", parsers.parse_buffer_to_ppm, 3),
        ):
            for separator in b" \t\r\n\v\f":
                with self.subTest(header=header, separator=separator):
                    pixels = [bytes([v]) * channels for v in b"# \n\0"]
                    prefix = header + bytes([separator])
                    pages = parse(b"".join(prefix + pixel for pixel in pixels))
                    self.assertEqual([page.tobytes() for page in pages], pixels)
            # CR is the delimiter and LF is the first sample, leaving one extra byte.
            with self.assertRaises(ValueError):
                parse(header + b"\r\n" + b"x" * channels)

    @unittest.skipIf(tracemalloc.is_tracing(), "Requires isolated allocation tracing")
    def test_netpbm_long_whitespace(self):
        data = b"P5" + b" " * (256 * 1024) + b"1 1 255\n#"
        Image.init()
        tracemalloc.start()
        try:
            (page,) = parsers.parse_buffer_to_pgm(data)
            _, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        self.assertLess(peak, 1024 * 1024)
        self.assertEqual(page.tobytes(), b"#")

    def test_lazy_pages_release_source_buffer(self):
        for parse, data in (
            (parsers.parse_buffer_to_png, self.encode("PNG", "blue")),
            (parsers.parse_buffer_to_jpeg, self.encode("JPEG", "blue")),
            (parsers.parse_buffer_to_ppm, b"P6 1 1 255\nabc"),
            (parsers.parse_buffer_to_pgm, b"P5 1 1 255\na"),
        ):
            with self.subTest(parse=parse):
                stream = bytearray(data * 24)
                page = parse(stream)[0]
                # A surviving memoryview prevents the source from being resized.
                stream.clear()
                with Image.open(BytesIO(data)) as reference:
                    self.assertEqual(page.tobytes(), reference.tobytes())

    def test_invalid_lengths(self):
        for parse, data in (
            (parsers.parse_buffer_to_png, b"\x89PNG\r\n\x1a\n\0\0\0\x01IENDabcde"),
            (parsers.parse_buffer_to_jpeg, b"\xff\xd8\xff\xe1\0\x01\xff\xd9"),
            (parsers.parse_buffer_to_ppm, b"P6 0 1 255\n"),
            (parsers.parse_buffer_to_pgm, b"P5 1 1 65536\nxx"),
        ):
            with self.subTest(parse=parse), self.assertRaises(ValueError):
                parse(data)

    def test_incomplete_streams(self):
        for parse, data in (
            (parsers.parse_buffer_to_png, self.encode("PNG", "blue")),
            (parsers.parse_buffer_to_jpeg, self.encode("JPEG", "blue")),
            (parsers.parse_buffer_to_ppm, b"P6 1 1 255\nabc"),
            (parsers.parse_buffer_to_pgm, b"P5 1 1 255\na"),
        ):
            with self.subTest(parse=parse):
                self.assertEqual(parse(b""), [])
                for tail in (data[:-1], b"bad magic"):
                    with self.assertRaises(ValueError):
                        parse(data + tail)


if __name__ == "__main__":
    unittest.main()
