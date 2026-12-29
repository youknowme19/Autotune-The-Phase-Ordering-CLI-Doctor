class Autotune < Formula
  desc "AI-guided compiler optimization and LLVM phase-ordering doctor for C/C++ workloads"
  homepage "https://github.com/youknowme19/Autotune-The-Phase-Ordering-CLI-Doctor"
  url "https://github.com/youknowme19/Autotune-The-Phase-Ordering-CLI-Doctor/archive/refs/tags/v0.5.1.tar.gz"
  sha256 "f5cff1bd548fb6b5599874526ae388e1a0fb00e2833dcd0b328cda929db5288d"
  license "Apache-2.0"
  head "https://github.com/youknowme19/Autotune-The-Phase-Ordering-CLI-Doctor.git", branch: "main"

  depends_on "llvm"
  depends_on "python@3.11"

  def install
    venv = virtualenv_create(libexec, "python3.11")
    venv.pip_install resources
    venv.pip_install_and_link buildpath
  end

  test do
    assert_match "Autotune v#{version}", shell_output("#{bin}/autotune doctor")
  end
end
