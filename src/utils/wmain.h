/* Copyright (C) 2026 J.F.Dockes
 *
 * This library is free software; you can redistribute it and/or
 * modify it under the terms of the GNU Lesser General Public
 * License as published by the Free Software Foundation; either
 * version 2.1 of the License, or (at your option) any later version.
 *
 * This library is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the GNU
 * Lesser General Public License for more details.
 *
 * You should have received a copy of the GNU Lesser General Public
 * License along with this library; if not, write to the Free Software
 * Foundation, Inc., 51 Franklin Street, Fifth Floor, Boston, MA
 *   02110-1301 USA
 */
#ifndef _WMAIN_H_INCLUDED
#define _WMAIN_H_INCLUDED
// Facilitate using wmain() on Windows and main() on Posix by converting from wchar_t or char argv
// to a vector<string> and a parallel vector<const char*> with conversion to utf-8 on Windows.
// With more recent versions of mingw, we could use -municode to enable wmain.
// Another workaround is to use main, then call GetCommandLineW and CommandLineToArgvW,
// to then call wmain(). If ever we need to build with mingw again.

#include "smallut.h"

#if defined(_WIN32) && defined(_MSC_VER)
#define USE_WMAIN 1
#endif

std::string thisprog;

/* Helper: wchartoutf8 overload to convert char * to std::string with null conversion */
inline std::string wchartoutf8(const char *in, int=0)
{
    return in;
}

/* Templated function to convert argv to utf8 std::string */
template <class Char>
static std::vector<const char*> argstovector(int argc, Char **argv, std::vector<std::string>&storage)
{
    std::vector<const char *> args(argc+1);
    storage.resize(argc);
    for (int i = 0; i < argc; i++) {
        storage[i] = wchartoutf8(argv[i]);
        args[i] = storage[i].c_str();
    }
    args[argc] = nullptr;
    pathut_setargv0(storage[0].c_str());
    thisprog = path_absolute(storage[0]);
    return args;
}

#endif // _WMAIN_H_INCLUDED
