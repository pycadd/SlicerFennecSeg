cmake_minimum_required(VERSION 3.16.3...3.19.7 FATAL_ERROR)

project(FennecSeg)

#-----------------------------------------------------------------------------
# Extension meta-information
set(EXTENSION_HOMEPAGE "https://github.com/pycadd/SlicerFennecSeg")
set(EXTENSION_CATEGORY "Segmentation")
set(EXTENSION_CONTRIBUTORS "PYCAD")
set(EXTENSION_DESCRIPTION "Fast CT segmentation with the compact FennecSeg models: abdominal organs, lungs and heart, vessels, vertebrae, ribs, large bones, muscles, brain, spinal cord, bowel and pelvic organs, about one second per model per scan on a GPU.")
set(EXTENSION_ICONURL "https://raw.githubusercontent.com/pycadd/SlicerFennecSeg/main/FennecSeg.png")
set(EXTENSION_SCREENSHOTURLS "https://raw.githubusercontent.com/pycadd/SlicerFennecSeg/main/Screenshot01.png")
set(EXTENSION_DEPENDS "PyTorch")

#-----------------------------------------------------------------------------
# Extension dependencies
find_package(Slicer REQUIRED)
include(${Slicer_USE_FILE})

#-----------------------------------------------------------------------------
# Extension modules
add_subdirectory(FennecSeg)

#-----------------------------------------------------------------------------
include(${Slicer_EXTENSION_GENERATE_CONFIG})
include(${Slicer_EXTENSION_CPACK})
