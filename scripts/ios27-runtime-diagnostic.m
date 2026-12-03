/* Original opt-in read-only runtime receipt; never invokes migration/private APIs. */
#import <Foundation/Foundation.h>
#include <sys/sysctl.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
#include "b2l-ios27-runtime-identity.h"

int main(void) {
    @autoreleasepool {
        char args[4096] = {0}, model[64] = {0};
        size_t args_bytes = sizeof(args), model_bytes = sizeof(model);
        if (sysctlbyname("kern.bootargs", args, &args_bytes, NULL, 0) ||
            sysctlbyname("hw.machine", model, &model_bytes, NULL, 0)) return 63;
        NSError *readError = nil;
        int fd = open("/System/Library/CoreServices/SystemVersion.plist", O_RDONLY|O_NOFOLLOW);
        struct stat info;
        if (fd < 0) return 64;
        if (fstat(fd, &info) || !S_ISREG(info.st_mode) || info.st_size <= 0 || info.st_size > 65536) {
            close(fd); return 64;
        }
        NSMutableData *plistData = [NSMutableData dataWithLength:(NSUInteger)info.st_size];
        unsigned char *destination = plistData.mutableBytes;
        size_t remaining = plistData.length;
        while (remaining) {
            ssize_t count = read(fd, destination, remaining);
            if (count <= 0) { close(fd); return 64; }
            destination += count; remaining -= (size_t)count;
        }
        if (close(fd)) return 64;
        id plist = [NSPropertyListSerialization propertyListWithData:plistData
            options:NSPropertyListImmutable format:NULL error:&readError];
        if (readError || ![plist isKindOfClass:NSDictionary.class]) return 64;
        id version = plist[@"ProductVersion"], build = plist[@"ProductBuildVersion"];
        if (![version isKindOfClass:NSString.class] || ![build isKindOfClass:NSString.class] ||
            !b2l_ios27_identity((unsigned)getuid(), model, model_bytes, args, args_bytes,
                               [version UTF8String], [build UTF8String])) return 64;
        NSDictionary *receipt = @{
            @"scope": @"read-only-fixed-ios27-runtime-diagnostic",
            @"model": @B2L_IOS27_MODEL, @"version": version, @"build": build,
            @"identityGatePassed": @YES, @"nativeMigrationInvoked": @NO,
            @"displayP3Verified": @NO, @"hardwareAcceptanceClaimed": @NO
        };
        NSError *error = nil;
        NSData *data = [NSJSONSerialization dataWithJSONObject:receipt options:0 error:&error];
        if (!data || error) return 65;
        const unsigned char *bytes = data.bytes;
        size_t left = data.length;
        while (left) {
            ssize_t count = write(STDOUT_FILENO, bytes, left);
            if (count <= 0) return 66;
            bytes += count;
            left -= (size_t)count;
        }
        return write(STDOUT_FILENO, "\n", 1) == 1 ? 0 : 67;
    }
}
