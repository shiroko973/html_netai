from setuptools import setup, find_packages

setup(
    name="html_netai",
    version="1.0.1",
    author="shiroko",
    author_email="3207774253@qq.com",
    description="AI 驱动的 HTML 网站生成工具：一句话生成完整网页",
    packages=find_packages(),
    install_requires=[
        "shiroko_netai>=2.1.0",
    ],
    entry_points={
        "console_scripts": [
            "htmlnet = html_netai.cli:main",
        ],
    },
    python_requires=">=3.6",
    keywords=["html", "ai", "generator", "web", "frontend"],
)