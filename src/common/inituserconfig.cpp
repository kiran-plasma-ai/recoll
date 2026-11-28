/* Copyright (C) 2024 J.F.Dockes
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
#include "inituserconfig.h"

#include <array>
#include <iostream>

#include "pathut.h"
#include "copyfile.h"
#include "log.h"
#include "rclutil.h"

static const char blurb0[] = 
    "# The system-wide configuration files for recoll are located in:\n"
    "#   ";
static const char blurb1[] = 
    "\n"
    "# The default configuration files are commented, you should take a look\n"
    "# at them for an explanation of what can be set (you could also take a look\n"
    "# at the manual instead).\n"
    "# Values set in this file will override the system-wide values for the file\n"
    "# with the same name in the central directory. The syntax for setting\n"
    "# values is identical.\n"
    ;

// Unac exceptions
// Swedish and Danish. 
static const std::string swedish_ex{
    u8"unac_except_trans = ää Ää öö Öö üü Üü ßss œoe Œoe æae Æae ﬁfi ﬂfl åå Åå"};
// German:
static const std::string german_ex{
    u8"unac_except_trans = ää Ää öö Öö üü Üü ßss œoe Œoe æae Æae ﬁfi ﬂfl"};

static std::array<const char *, 5> configfiles{
    "recoll.conf", "mimemap", "mimeconf", "mimeview", "fields"};

// Create initial user config by creating commented empty files
bool initUserConfig(const std::string& datadir, const std::string& confdir, std::string& reason)
{
    // Explanatory text
    std::string blurb = blurb0 + path_cat(datadir, "examples") + blurb1;

    auto direxisted = path_exists(confdir);

    // Use protective 700 mode to create the top configuration directory: documents can be
    // reconstructed from index data.
    if (!direxisted && !path_makepath(confdir, 0700)) {
        reason += std::string("mkdir(") + confdir + ") failed: "+ strerror(errno);
        return false;
    }

    // Backends is handled differently. At run time, only the data from the user configuration is
    // used, nothing comes from the shared directory. We copy the default file to the user
    // directory. It's the only one which we recreate if absent, mostly because, otherwise, it would
    // never have been enabled on existing config when the Joplin indexer came out.
    std::string src = path_cat(datadir, {"examples", "backends"});
    std::string dst = path_cat(confdir, "backends");
    if (!path_exists(dst)) {
        std::string reason;
        if (!copyfile(src, dst, reason)) {
            reason += std::string("Copying the backends file: ") + reason;
            LOGERR(reason);
        }
    }

    // Recreating the other optional files after the user may have removed them is ennoying, don't
    if (direxisted)
        return true;
    
    std::string lang = localelang();
    for (const auto& cnff : configfiles) {
        std::string dst = path_cat(confdir, cnff);
        if (!path_exists(dst)) {
            std::fstream output;
            if (path_streamopen(dst, std::ios::out, output)) {
                output << blurb << "\n";
                if (!strcmp(cnff, "recoll.conf")) {
                    // Add improved unac_except_trans for some languages
                    if (lang == "se" || lang == "dk" || lang == "no" || lang == "fi") {
                        output << swedish_ex << "\n";
                    } else if (lang == "de") {
                        output << german_ex << "\n";
                    }
                }
            } else {
                reason += std::string("open ") + dst + ": " + strerror(errno);
                return false;
            }
        }
    }
    
    return true;
}
