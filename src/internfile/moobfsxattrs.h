/* Copyright (C) 2026 J.F.Dockes
 *
 * License: GPL 2.1
 *
 * This program is free software; you can redistribute it and/or modify
 * it under the terms of the GNU General Public License as published by
 * the Free Software Foundation; either version 2.1 of the License, or
 * (at your option) any later version.
 *
 * This program is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 * GNU Lesser General Public License for more details.
 *
 * You should have received a copy of the GNU Lesser General Public License
 * along with this program; if not, write to the
 * Free Software Foundation, Inc.,
 * 51 Franklin Street, Fifth Floor, Boston, MA 02110-1301 USA.
 */
#ifndef _MOOBFSXATTRS_INCLUDED
#define _MOOBFSXATTRS_INCLUDED

#ifdef ENABLE_MOOBFS
#include <string>

extern std::string decode_moob_value(
    const std::string& path, const std::string& xkey, const std::string& value);

#endif // ENABLE_MOOBFS
#endif // _MOOBFSXATTRS_INCLUDED
