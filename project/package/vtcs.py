import os
import os.path
import re
import typing
import uuid
import xml.etree.ElementTree as et

import version as version_

VERSION_MARK_UUID = '6ec48144-6a94-42c3-beb2-2b3d4d9dd945'

def batch(wd, cmds:typing.Iterable[str]):

    for cmd in cmds:

        print('\n\n'+cmd+'\n\n')
        os.system(f'cd "{wd}" && {cmd}')

def reil (fn, fenc, pattern, repl):

    try:

        with open(fn, 'r', encoding=fenc) as fr:

            f_content_original = fr.read()
            with open(fn, 'w', encoding=fenc) as fw:

                fw.write(re.sub(pattern=pattern, string=f_content_original, repl=repl))

    except Exception as e:

        try:

            reil(fn, None, pattern, repl)
        
        except Exception as e2:
            
            print(f'ERROR on pre-processing file: {fn}')
            raise

def _prenewlined(s:str): return f'\n{s}' if s else ''

class NoProjectFound       (Exception): 

    def __init__(self, info:str): 
        
        self._info = info

    def __str__ (self): return f'csproj file (".csproj") not found{_prenewlined(self._info)}'

class MultipleProjectsFound(Exception): 

    def __init__(self, info:str, fns:typing.Iterable[str]): 
        
        self._fns  = tuple(fns)
        self._info = info

    @property
    def fns     (self): return self._fns
    def __str__ (self): return f'more than 1 project file (".csproj") found:\n\n{'\n'.join(f'>>> {fn}' for fn in self.fns)}\n\nMaybe, you gave the directory of a SOLUTION?\nA solution may contain multiple PROJECTs. In which case, the PROJECT directory whose version you wish to tag must be specified as the working directory directly, without recursive search.{_prenewlined(self._info)}'

class ProjectVersionNotDefined(Exception):

    def __init__(self, info:str): 

        self._info = info

    def __str__ (self): return f'csproj file (".csproj") does not include version information, expected at element "PropertyGroup" -> element "Version" -> text{_prenewlined(self._info)}'

def do_it(wd                :str, 
          git               :str,
          tag_message       :str,
          find_recurs       :bool    =True,
          auto_push         :bool    =False,
          remote            :str|None=None,
          extra_exc_info    :typing.Callable[[type],str]=lambda t: ''):

    version:str|None = None
    fns = list(                os.path.join(wd, fn)           for fn         in os.listdir(wd) if fn.endswith('.csproj')) if not find_recurs else \
          list(os.path.relpath(os.path.join(dp, fn),start=wd) for dp,dnn,fns in os.walk   (wd) \
                                                              for fn         in fns            if fn.endswith('.csproj'))
    if not fns     : raise NoProjectFound       (info=extra_exc_info(NoProjectFound))
    if len(fns) > 1: raise MultipleProjectsFound(info=extra_exc_info(MultipleProjectsFound),fns=fns)
    fn = fns[0]
    with open(fn, 'r', encoding='utf-8') as f:

        try:
            
            version = et.parse(f).find('PropertyGroup').find(f'Version').text

        except:

            raise ProjectVersionNotDefined(info=extra_exc_info(ProjectVersionNotDefined))

    print(f'MS C# project version: {version}')
    version_.do_it(wd         =wd,
                   git        =git,
                   version    =version,
                   tag_message=tag_message,
                   auto_push  =auto_push,
                   remote     =remote)

if __name__ == '__main__':

    import argparse
    import env

    class A:

        WORKING_DIRECTORY = 'wd'
        GIT               = 'git'
        VERSION_MESSAGE   = 'm'
        FIND_RECURSIVE    = 'r'
        AUTO_PUSH         = 'push'
        REMOTE            = 'remote'

    p = argparse.ArgumentParser(formatter_class=argparse.RawTextHelpFormatter,
                                description    ='Version a .NET C# project with a git tag\nThe version number will be read from the project file (.csproj).')
    p.add_argument(f'--{A.WORKING_DIRECTORY}',
                   help   ='working directory\nDefaults to current\nUse this option to specify the project directory, in case there are multiple projects in the solution.',
                   default='.')
    p.add_argument(f'--{A.GIT}', 
                   help   ='git command\nDefaults to \'git\'',
                   default=env.Vars.GIT.get_or('git'))
    p.add_argument(f'--{A.VERSION_MESSAGE}' , 
                   help   ='version message, as the git tag\'s message',
                   default='')
    p.add_argument(f'--{A.AUTO_PUSH}',
                   help   ='auto-push tag to remote',
                   action='store_true')
    p.add_argument(f'--{A.REMOTE}',
                   help   ='name of git remote')
    p.add_argument(f'--{A.FIND_RECURSIVE}',
                   help   =f'search for the project file recursively i.e. in all sub-directories of the working directory\nThis may create a conflict with nested project directories. In such case, don\'t pass this options and specify the project directory directly with --{repr(A.WORKING_DIRECTORY)}',
                   action ='store_true')
    # parse
    def get(a:str,_args=p.parse_args()): return getattr(_args,a)
    # do it
    do_it(wd         =get(A.WORKING_DIRECTORY),
          git        =get(A.GIT),
          tag_message=get(A.VERSION_MESSAGE),
          find_recurs=get(A.FIND_RECURSIVE),
          auto_push  =get(A.AUTO_PUSH),
          remote     =get(A.REMOTE),
          extra_exc_info=lambda t,_d={MultipleProjectsFound: f'Use option --{A.WORKING_DIRECTORY}.',
                                      NoProjectFound       : f'Use either option --{A.WORKING_DIRECTORY} to specify the project directory or --{A.FIND_RECURSIVE} to search for the project file within sub-directories.'}: _d.get(t,''))
