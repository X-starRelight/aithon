import PyInstaller.__main__ as pyi
import os
import sys
import shutil
import pathlib

BuildList = [
    'aiip.py',
    'aithon.py',
    'aithonInstallPackages.py',
    'aitn.py',
    'Editor.py',
]

# 定义GUI程序列表
GUI_APPS = ['aitn.py', 'Editor.py']

# 定义每个程序的特殊配置（如果需要）
APP_CONFIGS = {
    # 可以为特定程序添加自定义配置
    # 'Editor.py': {
    #     'additional_files': ['icons/', 'config/'],
    #     'hidden_imports': ['tkinter.ttk']
    # }
}

def build_single_app(app_name: str):
    """打包单个应用程序"""
    if not os.path.exists(app_name):
        print(f"警告: 文件 {app_name} 不存在，跳过打包")
        return False
        
    # 基本参数
    args = [app_name, '--clean', '--noconfirm', '--onefile']
    
    # 为 GUI 程序添加特殊参数
    if app_name in GUI_APPS:
        if app_name != 'Editor.py':
            args.extend(['--windowed'])
        else:
            pass
    
    # 将这个文件所在的目录放到 args 中，对应的是 根目录
    folder = pathlib.Path(__file__).parent.absolute()
    # 定义需要添加的数据目录
    data_dirs = ['AITN', 'codes', 'Python313Win', 'Workflow']
    for dir_name in data_dirs:
        source_path = os.path.join(folder, dir_name)
        args.extend(['--add-data', f'{source_path}{os.pathsep}./{dir_name}'])
    
    # 添加输出路径
    args.extend([
        '--distpath', '../aithon_output/dist',
        '--workpath', '../aithon_output/build', 
        '--specpath', '../aithon_output/spec'
    ])
    
    # 添加项目依赖的隐藏导入
    hidden_imports = [
        'colorama',
        'fastcore',
        'ghapi',
        'lark',
        'PIL',              # Pillow 的模块名是 PIL
        'py7zr',
        'pyperclip',
        'pywinstyles',
        'yaml',             # PyYAML 的模块名是 yaml
        'requests',         # Requests 的模块名是 requests（小写）
        'sounddevice',
        'soundfile',
        'tkintertools',
        'urllib3',
    ]
    
    for imp in hidden_imports:
        args.extend(['--hidden-import', imp])
    
    # 如果有额外配置
    if app_name in APP_CONFIGS:
        config = APP_CONFIGS[app_name]
        # 可以在这里添加额外的配置处理
    
    # 怎么让这些打包到 build 目录，而不是直接打包到 build/文件名 目录下
    # # 可以在 args 中添加 --distpath 参数，指定输出路径
    # args.extend(['--distpath', 'build'])
    
    print(f"正在打包 {app_name}...")
    try:
        pyi.run(args)
        # 移动打包后的文件到 dist 目录
        shutil.copyfile(f'../aithon_output/dist/{app_name.split(".")[0]}/{app_name.split(".")[0]}.exe', f'../aithon_output/output/{app_name.split(".")[0]}.exe')
        shutil.copytree(f'../aithon_output/dist/{app_name.split(".")[0]}/_internal/', f'../aithon_output/output/_internal/', dirs_exist_ok=True)
        # 移除 dist 目录
        shutil.rmtree(f'../aithon_output/dist/{app_name.split(".")[0]}')
        print(f"✓ {app_name} 打包完成")
        return True
    except Exception as e:
        print(f"✗ {app_name} 打包失败: {e}")
        raise e
        return False

def main():
    """主函数"""
    print("开始批量打包应用程序...")
    print(f"需要打包的文件: {BuildList}")
    
    # 创建必要的目录
    for directory in ['../aithon_output/dist', '../aithon_output/build', '../aithon_output/spec', '../aithon_output/output']:
        if not os.path.exists(directory):
            os.makedirs(directory)
    
    success_count = 0
    failed_count = 0
    
    for item in BuildList:
        if build_single_app(item):
            success_count += 1
        else:
            failed_count += 1
    
    print(f"\n打包完成统计:")
    print(f"成功: {success_count}")
    print(f"失败: {failed_count}")
    print(f"总计: {len(BuildList)}")

if __name__ == '__main__':
    main()
