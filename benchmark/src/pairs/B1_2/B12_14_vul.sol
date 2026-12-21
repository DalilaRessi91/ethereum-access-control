// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

interface IAuthority {
    function checkOwner(address account) external view;
}

contract Vault {
    IAuthority public authority;

    constructor(IAuthority authority_) payable {
        authority = authority_;
    }

    receive() external payable {}

    function close(address payable to) external {
        try authority.checkOwner(msg.sender) {} catch {}
        selfdestruct(to);
    }
}
