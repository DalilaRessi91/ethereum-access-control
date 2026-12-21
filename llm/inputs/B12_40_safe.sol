// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

interface IAuthority {
    function canCall(address user, address target, bytes4 sig) external view returns (bool);
}

contract Treasury {
    IAuthority public immutable authority;

    constructor(IAuthority authority_) payable {
        authority = authority_;
    }

    receive() external payable {}

    function withdraw(address payable to, uint256 amount) external {
        require(authority.canCall(msg.sender, address(this), msg.sig));
        to.transfer(amount);
    }
}
