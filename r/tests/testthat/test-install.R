test_that("every released platform maps to its target triple", {
  expect_equal(target_triple("Darwin", "aarch64"), "aarch64-apple-darwin")
  expect_equal(target_triple("Darwin", "x86_64"), "x86_64-apple-darwin")
  expect_equal(target_triple("Linux", "aarch64"), "aarch64-unknown-linux-musl")
  expect_equal(target_triple("Linux", "x86_64"), "x86_64-unknown-linux-musl")
  expect_equal(target_triple("Windows", "x86_64"), "x86_64-pc-windows-msvc")
})

test_that("a platform without a released binary is an error", {
  expect_error(target_triple("SunOS", "sparc"), "SunOS sparc")
  expect_error(target_triple("Windows", "aarch64"), "no released binary")
})

test_that("this platform is one we build for", {
  expect_true(
    dd_target() %in%
      c(
        "aarch64-apple-darwin",
        "x86_64-apple-darwin",
        "aarch64-unknown-linux-musl",
        "x86_64-unknown-linux-musl",
        "x86_64-pc-windows-msvc"
      )
  )
})

test_that("a corrupted download is rejected", {
  dir <- withr::local_tempdir()
  archive <- file.path(dir, "data-dict-cli-x86_64-apple-darwin.tar.xz")
  writeLines("not an archive", archive)
  sums <- paste0(archive, ".sha256")

  writeLines(paste0(strrep("0", 64), "  ", basename(archive)), sums)
  expect_error(verify_sha256(sums, archive), "Checksum mismatch")

  hash <- cli::hash_file_sha256(archive)
  writeLines(paste0(hash, "  ", basename(archive)), sums)
  expect_equal(verify_sha256(sums, archive), hash)
})

test_that("dd_install downloads a working binary", {
  skip_on_cran()
  cache <- withr::local_tempdir()
  withr::local_envvar(R_USER_CACHE_DIR = cache)

  path <- dd_install(quiet = TRUE)
  expect_true(file.exists(path))
  expect_match(system2(path, "--version", stdout = TRUE), "^data-dict ")
})

test_that("dd_install creates the directory of a custom `dest`", {
  skip_on_os("windows")
  folder <- paste0("data-dict-cli-", dd_target())
  asset <- paste0(folder, ".tar.xz")

  stage <- withr::local_tempdir()
  dir.create(file.path(stage, folder))
  writeLines("#!/bin/sh", file.path(stage, folder, "data-dict"))
  release <- withr::local_tempdir()
  downloads <- file.path(release, "latest", "download")
  dir.create(downloads, recursive = TRUE)
  archive <- file.path(downloads, asset)
  withr::with_dir(
    stage,
    utils::tar(archive, folder, compression = "xz", tar = "internal")
  )
  writeLines(
    paste0(cli::hash_file_sha256(archive), "  ", asset),
    paste0(archive, ".sha256")
  )
  local_mocked_bindings(base_url = paste0("file://", release))

  cache <- withr::local_tempdir()
  withr::local_envvar(R_USER_CACHE_DIR = file.path(cache, "cache"))
  dest <- file.path(withr::local_tempdir(), "new", "bin", "data-dict")

  expect_equal(dd_install(dest = dest, quiet = TRUE), dest)
  expect_true(file.exists(dest))
  # The default location is not touched when installing somewhere else.
  expect_false(dir.exists(dd_dir()))
})
